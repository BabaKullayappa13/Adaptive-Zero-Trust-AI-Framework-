import os
import secrets
import hashlib
import hmac
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any, Union
import bcrypt
import jwt
from jwt import PyJWKClient, PyJWKClientError
from urllib.parse import urlparse
import pyotp
from dotenv import load_dotenv
from fastapi import HTTPException, Security, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from neon_network import create_resilient_sync_client, classify_neon_error, resolve_host
from env_config import clean_env_value, env_has_control_chars, first_env_url, normalize_url

load_dotenv()

env_name = clean_env_value(os.getenv("ENVIRONMENT") or os.getenv("APP_ENV") or "development").lower()
_raw_secret = clean_env_value(os.getenv("SECRET_KEY"))
if env_name in ("production", "prod"):
    if not _raw_secret or _raw_secret == "adaptive-zero-trust-ai-framework-secure-signing-key-2026":
        raise RuntimeError("[Security] FATAL: Production environment requires a strong, unique SECRET_KEY environment variable. Default fallback rejected.")
SECRET_KEY = _raw_secret or "adaptive-zero-trust-ai-framework-secure-signing-key-2026"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(clean_env_value(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES")) or "60")
REFRESH_TOKEN_EXPIRE_DAYS = 7
MFA_ISSUER = clean_env_value(os.getenv("MFA_ISSUER")) or "Adaptive Zero Trust AI"

# Neon Auth & JWKS Configuration (values are normalized to ignore stray line breaks)
NEON_AUTH_URL = first_env_url("NEON_AUTH_URL", "NEON_AUTH_BASE_URL", "NEXT_PUBLIC_NEON_AUTH_URL")
NEON_AUTH_JWKS_URL = first_env_url("NEON_AUTH_JWKS_URL")
if not NEON_AUTH_JWKS_URL and NEON_AUTH_URL:
    NEON_AUTH_JWKS_URL = f"{NEON_AUTH_URL}/.well-known/jwks.json"
_NEON_AUTH_ISSUER_RAW = clean_env_value(os.getenv("NEON_AUTH_ISSUER"))
NEON_AUTH_ISSUER = normalize_url(_NEON_AUTH_ISSUER_RAW) or (_NEON_AUTH_ISSUER_RAW.rstrip("/") or None)
NEON_AUTH_AUDIENCE = clean_env_value(os.getenv("NEON_AUTH_AUDIENCE")) or None

NEON_CONFIG_WARNINGS = [
    f"{name} contained whitespace or control characters that were normalized at startup."
    for name in ("NEON_AUTH_URL", "NEON_AUTH_BASE_URL", "NEON_AUTH_JWKS_URL", "NEON_AUTH_ISSUER")
    if env_has_control_chars(name)
]

_jwks_clients: Dict[str, PyJWKClient] = {}


class ResilientPyJWKClient(PyJWKClient):
    """PyJWKClient that falls back to RFC 8484 DoH when OS DNS refuses Neon host lookups."""

    def fetch_data(self) -> Any:
        try:
            with create_resilient_sync_client(timeout=float(self.timeout or 10)) as client:
                resp = client.get(self.uri, headers=self.headers or {})
                resp.raise_for_status()
                return resp.json()
        except Exception as e:
            raise PyJWKClientError(f'Fail to fetch data from the url, err: "{e}"') from e


def get_jwks_client(jwks_url: Optional[str] = None) -> Optional[PyJWKClient]:
    """Get or initialize cached ResilientPyJWKClient with key rotation support"""
    target_url = jwks_url or NEON_AUTH_JWKS_URL
    if not target_url:
        return None
    if target_url not in _jwks_clients:
        try:
            _jwks_clients[target_url] = ResilientPyJWKClient(target_url, cache_jwk_set=True, lifespan=3600)
        except Exception as e:
            print(f"[Security] Failed to initialize PyJWKClient for {target_url}: {e}")
            return None
    return _jwks_clients.get(target_url)


def get_jwks_status() -> Dict[str, Any]:
    """Diagnostic check for Neon Auth and JWKS configuration"""
    active_keys = 0
    key_ids = []
    supported_algorithms = ["EdDSA", "RS256", "ES256"]
    reachable = False
    dns_source = None
    error_category = None
    error_detail = None

    if NEON_AUTH_JWKS_URL:
        try:
            parsed = urlparse(NEON_AUTH_JWKS_URL)
            if parsed.hostname:
                _, dns_source = resolve_host(parsed.hostname, parsed.port or 443)
            client = get_jwks_client()
            if client:
                jwk_set = client.get_jwk_set()
                active_keys = len(jwk_set.keys)
                key_ids = [k.key_id for k in jwk_set.keys if getattr(k, "key_id", None)]
                reachable = True
        except Exception as e:
            reachable = False
            diag = classify_neon_error(e, NEON_AUTH_JWKS_URL)
            error_category = diag["category"]
            error_detail = diag["message"]

    return {
        "status": "healthy" if (NEON_AUTH_JWKS_URL and reachable) else ("configured" if NEON_AUTH_JWKS_URL else "unconfigured"),
        "configured": bool(NEON_AUTH_JWKS_URL),
        "jwks_url": NEON_AUTH_JWKS_URL or "Not configured",
        "neon_auth_url": NEON_AUTH_URL or "Not configured",
        "issuer": NEON_AUTH_ISSUER or "Not enforced",
        "audience": NEON_AUTH_AUDIENCE or "Not enforced",
        "algorithm": "RS256",
        "algorithms_supported": supported_algorithms,
        "reachable": reachable,
        "dns_source": dns_source,
        "error_category": error_category,
        "error_detail": error_detail,
        "active_keys_count": active_keys,
        "key_ids": key_ids,
        "config_warnings": list(NEON_CONFIG_WARNINGS),
    }


def verify_neon_jwks_token(token: str) -> Dict[str, Any]:
    """
    Verify an asymmetric token (EdDSA / RS256 / ES256) against hosted Neon Auth JWKS keys.
    Validates algorithm allowlist, key ID (kid) with key-rotation retry, signature,
    expiration (exp), issuer, and audience.
    """
    allowed_algs = ["EdDSA", "RS256", "ES256"]
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg")
        if alg not in allowed_algs:
            raise HTTPException(status_code=401, detail="Unsupported asymmetric token algorithm.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=401, detail="Malformed JWT header.")

    jwks_client = get_jwks_client()
    if not jwks_client:
        raise HTTPException(status_code=503, detail="Neon Auth JWKS endpoint is not configured")

    expected_issuer = NEON_AUTH_ISSUER
    if not expected_issuer and NEON_AUTH_URL:
        parsed_na = urlparse(NEON_AUTH_URL)
        if parsed_na.scheme and parsed_na.netloc:
            expected_issuer = f"{parsed_na.scheme}://{parsed_na.netloc}"

    if env_name in ("production", "prod") and not expected_issuer:
        raise HTTPException(status_code=503, detail="Neon Auth issuer configuration is required in production.")

    try:
        try:
            signing_key = jwks_client.get_signing_key_from_jwt(token)
        except PyJWKClientError:
            # Handle JWKS key rotation by clearing cache and retrying once
            _jwks_clients.pop(NEON_AUTH_JWKS_URL, None)
            refreshed_client = get_jwks_client()
            if not refreshed_client:
                raise
            signing_key = refreshed_client.get_signing_key_from_jwt(token)

        decode_options = {
            "verify_signature": True,
            "verify_exp": True,
            "verify_iss": bool(expected_issuer),
            "verify_aud": bool(NEON_AUTH_AUDIENCE),
            "require": ["exp"]
        }
        decode_kwargs: Dict[str, Any] = {
            "algorithms": allowed_algs,
            "options": decode_options,
        }
        if expected_issuer:
            decode_kwargs["issuer"] = expected_issuer
        if NEON_AUTH_AUDIENCE:
            decode_kwargs["audience"] = NEON_AUTH_AUDIENCE

        try:
            payload = jwt.decode(token, signing_key.key, **decode_kwargs)
        except jwt.InvalidIssuerError:
            # Neon Auth tokens may carry either origin or full auth base path as issuer
            if not NEON_AUTH_ISSUER and NEON_AUTH_URL and expected_issuer != NEON_AUTH_URL.rstrip("/"):
                decode_kwargs["issuer"] = NEON_AUTH_URL.rstrip("/")
                payload = jwt.decode(token, signing_key.key, **decode_kwargs)
            else:
                raise

        if "sub" not in payload and "id" in payload:
            payload["sub"] = payload["id"]
        if not payload.get("sub"):
            raise HTTPException(status_code=401, detail="Neon Auth token missing subject identifier.")
        if "type" not in payload:
            payload["type"] = "access"
        return payload
    except HTTPException:
        raise
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Neon Auth token has expired")
    except PyJWKClientError as e:
        raise HTTPException(status_code=401, detail=f"JWKS key resolution failed: {str(e)}")
    except jwt.InvalidTokenError as e:
        raise HTTPException(status_code=401, detail=f"Invalid Neon Auth token: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Token verification failed: {str(e)}")

bearer_scheme = HTTPBearer(auto_error=False)

_BCRYPT_SHA256_PREFIX = "bcrypt-sha256$"


def validate_password_strength(password: str) -> tuple[bool, str]:
    """Enforce strong password policy: 8+ chars with uppercase, lowercase, digit, and special character."""
    if not password or not isinstance(password, str):
        return False, "Password cannot be empty."
    if len(password.encode("utf-8")) > 512:
        return False, "Password exceeds maximum supported length of 512 bytes."
    if not password.strip():
        return False, "Password cannot consist solely of whitespace."

    missing: list[str] = []
    if len(password) < 8:
        missing.append("at least 8 characters")
    if not any(ch.isupper() for ch in password):
        missing.append("an uppercase letter (A-Z)")
    if not any(ch.islower() for ch in password):
        missing.append("a lowercase letter (a-z)")
    if not any(ch.isdigit() for ch in password):
        missing.append("a numeric digit (0-9)")
    if not any(not ch.isalnum() and not ch.isspace() for ch in password):
        missing.append("a special character (e.g. @, #, $, %, &, !, *)")

    if missing:
        return False, f"Password must include {', '.join(missing)}."
    return True, "Password meets policy requirements."


def _sha256_prehash(password_bytes: bytes) -> bytes:
    return hashlib.sha256(password_bytes).hexdigest().encode("ascii")


def hash_password(password: str) -> str:
    """
    Securely hash a plain password using salted bcrypt.
    Passwords longer than 72 bytes are pre-hashed with SHA-256 (tagged with `bcrypt-sha256$`)
    so full entropy is preserved without silent 72-byte truncation collisions.
    """
    password_bytes = password.encode("utf-8") if isinstance(password, str) else bytes(password)
    salt = bcrypt.gensalt(rounds=12)
    if len(password_bytes) > 72:
        digest = _sha256_prehash(password_bytes)
        return _BCRYPT_SHA256_PREFIX + bcrypt.hashpw(digest, salt).decode("utf-8")
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its bcrypt or bcrypt-sha256 hash safely."""
    try:
        if not plain_password or not hashed_password:
            return False
        pwd_bytes = plain_password.encode("utf-8")
        if hashed_password.startswith(_BCRYPT_SHA256_PREFIX):
            raw_hash = hashed_password[len(_BCRYPT_SHA256_PREFIX):].encode("utf-8")
            return bcrypt.checkpw(_sha256_prehash(pwd_bytes), raw_hash)
        if len(pwd_bytes) > 72:
            # Never silently truncate >72-byte passwords against legacy raw bcrypt hashes
            return False
        return bcrypt.checkpw(pwd_bytes, hashed_password.encode("utf-8"))
    except Exception as e:
        print(f"[Security] Password verification error: {e}")
        return False


def validate_secure_pin_strength(pin: str) -> tuple[bool, str]:
    """
    Validate that the Secret PIN is secure and meets zero-trust requirements:
    - Exactly 6 numeric digits
    - Rejects common weak sequences and repeated digits (e.g. 123456, 654321, 000000, 123123)
    """
    if not pin or not isinstance(pin, str):
        return False, "Secret PIN cannot be empty."

    pin_clean = pin.strip()
    if not pin_clean.isdigit():
        return False, "Secret PIN must contain only numeric digits."

    if len(pin_clean) != 6:
        return False, "Secret PIN must be exactly 6 numeric digits."

    # Check for all identical digits (e.g. 000000, 111111)
    if len(set(pin_clean)) == 1:
        return False, "Insecure PIN: PIN cannot consist of identical repeated digits."

    # Common blacklisted insecure 6-digit PIN patterns
    weak_patterns = {
        "123456", "654321", "000000", "111111", "222222", "333333", "444444",
        "555555", "666666", "777777", "888888", "999999", "123123", "121212",
        "012345", "987654", "112233", "111222", "222111", "456789", "987650"
    }
    if pin_clean in weak_patterns:
        return False, "Insecure PIN: This sequence is too common and easily guessed. Please choose a stronger 6-digit PIN."

    return True, "Valid Secure PIN."


def hash_secret_pin(pin: str) -> str:
    """Securely hash a Secret PIN using salted bcrypt"""
    if isinstance(pin, str):
        pin_bytes = pin.strip().encode("utf-8")
    else:
        pin_bytes = bytes(pin)
    pin_bytes = pin_bytes[:72]
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(pin_bytes, salt).decode("utf-8")


def verify_secret_pin(plain_pin: str, hashed_pin: str) -> bool:
    """Verify a plain Secret PIN against its bcrypt hash"""
    try:
        if not plain_pin or not hashed_pin:
            return False
        pin_bytes = plain_pin.strip().encode("utf-8")[:72]
        hash_bytes = hashed_pin.encode("utf-8")
        return bcrypt.checkpw(pin_bytes, hash_bytes)
    except Exception as e:
        print(f"[Security] Secret PIN verification error: {e}")
        return False


def create_access_token(
    user_id: str,
    email: str = "",
    role: str = "operator",
    session_id: Optional[str] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Issue a signed JWT access token"""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    payload = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "sid": session_id,
        "type": "access",
        "exp": expire,
        "iat": now,
        "jti": secrets.token_hex(16)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_refresh_token(
    user_id: str,
    session_id: Optional[str] = None
) -> str:
    """Issue a signed JWT refresh token"""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(user_id),
        "sid": session_id,
        "type": "refresh",
        "exp": expire,
        "iat": now,
        "jti": secrets.token_hex(16)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def create_challenge_token(
    user_id: str,
    email: str,
    challenge_id: Optional[str] = None,
    challenge_type: str = "PIN_OR_TOTP",
    risk_score: float = 50.0,
    session_id: Optional[str] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Issue a short-lived token for multi-factor or step-up challenge verification (default 5 min; 15 min for PIN_SETUP)"""
    import secrets as _secrets
    now = datetime.now(timezone.utc)
    if expires_delta is not None:
        expire = now + expires_delta
    elif challenge_type == "PIN_SETUP":
        expire = now + timedelta(minutes=int(os.getenv("PIN_SETUP_TOKEN_EXPIRE_MINUTES", "15")))
    else:
        expire = now + timedelta(minutes=5)
    payload = {
        "sub": str(user_id),
        "email": email,
        "cid": challenge_id,
        "challenge_type": challenge_type,
        "risk_score": risk_score,
        "sid": session_id,
        "jti": _secrets.token_hex(16),
        "type": "challenge",
        "exp": expire,
        "iat": now
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str, expected_type: Optional[str] = "access") -> Dict[str, Any]:
    """
    Decode and validate a signed JWT token.
    Automatically detects asymmetric RS256 (Neon Auth JWKS) vs symmetric HS256 tokens.
    """
    if not token or not isinstance(token, str):
        raise HTTPException(status_code=401, detail="Invalid token format")

    token_str = token.strip()
    
    # Inspect unverified header to determine signing algorithm and kid
    try:
        unverified_header = jwt.get_unverified_header(token_str)
        alg = unverified_header.get("alg", "HS256")
        has_kid = bool(unverified_header.get("kid"))
    except Exception:
        alg = "HS256"
        has_kid = False

    # Route to JWKS verification if RS256, EdDSA, ES256 or kid is present
    if alg in ["RS256", "EdDSA", "ES256"] or has_kid:
        payload = verify_neon_jwks_token(token_str)
        payload["_auth_source"] = "neon_auth_jwks"
        return payload

    # Symmetric HS256 token verification
    try:
        payload = jwt.decode(token_str, SECRET_KEY, algorithms=[ALGORITHM])
        if expected_type and payload.get("type") != expected_type:
            raise HTTPException(status_code=401, detail=f"Expected token of type '{expected_type}'")
        payload["_auth_source"] = "adaptive_zero_trust"
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


def verify_token(token: str, expected_type: str = "access") -> Optional[str]:
    """Verify token and return user_id if valid"""
    try:
        payload = decode_token(token, expected_type=expected_type)
        return payload.get("sub") or payload.get("id")
    except Exception:
        return None


def generate_totp_secret() -> str:
    """Generate base32 TOTP secret"""
    return pyotp.random_base32()


def get_totp_uri(secret: str, email: str) -> str:
    """Get otpauth URI for QR code generation"""
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=email, issuer_name=MFA_ISSUER)


def verify_totp(secret: str, code: str) -> bool:
    """Verify a TOTP code against the secret key (window=1 allows ±30 sec clock drift)"""
    if not secret or not code:
        return False
    try:
        totp = pyotp.TOTP(secret)
        return totp.verify(code.strip(), valid_window=1)
    except Exception as e:
        print(f"[Security] TOTP verification error: {e}")
        return False


async def revoke_token_jti(jti: Optional[str], expires_at: Optional[datetime] = None) -> None:
    """Persistently record a revoked token JTI to block replay attacks."""
    if not jti:
        return
    exp = expires_at or (datetime.now(timezone.utc) + timedelta(days=7))
    try:
        from database import db_manager
        async with db_manager.get_connection() as conn:
            await conn.execute(
                """INSERT INTO revoked_tokens (jti, expires_at, revoked_at)
                   VALUES (%s, %s, NOW())
                   ON CONFLICT (jti) DO NOTHING""",
                (str(jti), exp),
            )
            await conn.commit()
    except Exception:
        pass


async def is_token_jti_revoked(jti: Optional[str]) -> bool:
    if not jti:
        return False
    try:
        from database import db_manager
        async with db_manager.get_connection() as conn:
            res = await conn.execute("SELECT 1 FROM revoked_tokens WHERE jti = %s", (str(jti),))
            return (await res.fetchone()) is not None
    except Exception:
        return False


def _parse_iso_dt(val: Any) -> Optional[datetime]:
    if not val:
        return None
    if isinstance(val, datetime):
        return val if val.tzinfo else val.replace(tzinfo=timezone.utc)
    if isinstance(val, str):
        try:
            dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
            return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        except Exception:
            return None
    return None


async def _authenticate_user_request(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials],
    allow_locked: bool = False,
) -> Dict[str, Any]:
    """
    Core JWT/session verification helper shared by get_current_user and get_current_user_allow_locked.
    When allow_locked=True, permits session_status == 'LOCKED' and inactivity timeout strictly for
    session recovery (/api/session/unlock) and explicit logout (/api/auth/logout), while still
    enforcing JWT validity, JTI revocation, account status, ownership, REVOKED/EXPIRED, and expires_at.
    """
    token: Optional[str] = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    elif request.cookies.get("admin_jwt"):
        token = request.cookies.get("admin_jwt")
    if not token:
        raise HTTPException(status_code=401, detail="Authentication credentials required")

    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub") or payload.get("id") or payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload: missing user identifier")

    token_jti = payload.get("jti")
    if await is_token_jti_revoked(token_jti):
        raise HTTPException(status_code=401, detail="Token has been revoked. Please re-authenticate.")

    session_id = payload.get("sid") or payload.get("session_id")
    role = payload.get("role", "operator")
    user_email = payload.get("email", "")
    auth_source = payload.get("_auth_source", "unknown")

    # Validate user_id format
    import uuid as _uuid_mod
    try:
        valid_user_uuid = str(_uuid_mod.UUID(str(user_id)))
    except (ValueError, AttributeError):
        if str(user_id) == "admin" and payload.get("role") == "admin" and auth_source == "adaptive_zero_trust":
            from database import db_manager
            if session_id and str(session_id) != "admin-session":
                async with db_manager.get_connection() as conn:
                    a_res = await conn.execute(
                        "SELECT is_active, expires_at, token_jti FROM admin_sessions WHERE session_id = %s",
                        (str(session_id),)
                    )
                    a_row = await a_res.fetchone()
                    if not a_row or not a_row[0]:
                        raise HTTPException(status_code=401, detail="Admin session has been revoked or expired.")
                    exp_dt = _parse_iso_dt(a_row[1])
                    if exp_dt and exp_dt <= datetime.now(timezone.utc):
                        raise HTTPException(status_code=401, detail="Admin session has expired.")
                    if token_jti and a_row[2] and str(a_row[2]) != str(token_jti):
                        raise HTTPException(status_code=401, detail="Admin session token mismatch.")
            return {
                "id": "admin",
                "email": user_email or clean_env_value(os.getenv("ADMIN_EMAIL")) or "admin@gateway.internal",
                "role": "admin",
                "session_id": str(session_id) if session_id else None,
                "auth_source": "admin_jwt"
            }
        raise HTTPException(status_code=401, detail="Invalid user identifier format.")

    # Authoritative account state validation & role enforcement from Database
    from database import db_manager
    async with db_manager.get_connection() as conn:
        # 1. Authoritative check: User MUST exist in database (Fail-Closed against deleted users)
        u_res = await conn.execute(
            """SELECT role, is_active, email, is_suspended, suspended_until, 
                      suspension_reason, is_blocked, block_reason, email_verified 
               FROM users WHERE id = %s""",
            (valid_user_uuid,)
        )
        u_row = await u_res.fetchone()
        if not u_row:
            raise HTTPException(
                status_code=401,
                detail="User account no longer exists or has been deleted."
            )

        (db_role, is_user_active, db_email, is_suspended, suspended_until,
         suspension_reason, is_blocked, block_reason, db_email_verified) = u_row

        if not is_user_active:
            raise HTTPException(
                status_code=403,
                detail="Account is disabled. Contact system administrator."
            )

        if is_blocked:
            raise HTTPException(
                status_code=403,
                detail=f"Account has been blocked by administrator. Reason: {block_reason or 'Security policy enforcement'}"
            )

        if is_suspended:
            now_utc = datetime.now(timezone.utc)
            is_still_suspended = True
            if suspended_until:
                s_dt = _parse_iso_dt(suspended_until)
                if s_dt and s_dt <= now_utc:
                    is_still_suspended = False
                    await conn.execute(
                        "UPDATE users SET is_suspended = FALSE, suspended_until = NULL, suspension_reason = NULL WHERE id = %s",
                        (valid_user_uuid,)
                    )
                    await conn.commit()
            if is_still_suspended:
                until_str = f" until {suspended_until}" if suspended_until else ""
                raise HTTPException(
                    status_code=403,
                    detail=f"Account is temporarily suspended{until_str}. Reason: {suspension_reason or 'Administrative review'}"
                )

        if db_role:
            role = db_role
        if db_email:
            user_email = db_email

        # Explicit policy for Neon-issued asymmetric tokens: require verified email in DB
        if auth_source == "neon_auth_jwks" and not db_email_verified:
            raise HTTPException(
                status_code=403,
                detail="Verified email is required before accessing protected resources."
            )

        # 2. Strict session binding & ownership check for locally issued user tokens
        if auth_source == "adaptive_zero_trust" and not session_id:
            raise HTTPException(
                status_code=401,
                detail="Session binding required. Please re-authenticate."
            )

        if session_id:
            try:
                s_id_int = int(session_id)
                s_res = await conn.execute(
                    """SELECT is_active, session_status, locked_at, expires_at, last_activity, inactivity_threshold_seconds
                       FROM user_sessions WHERE id = %s AND user_id = %s""",
                    (s_id_int, valid_user_uuid)
                )
            except ValueError:
                s_res = await conn.execute(
                    """SELECT is_active, session_status, locked_at, expires_at, last_activity, inactivity_threshold_seconds
                       FROM user_sessions WHERE session_token = %s AND user_id = %s""",
                    (str(session_id), valid_user_uuid)
                )
            s_row = await s_res.fetchone()
            if not s_row:
                raise HTTPException(
                    status_code=401,
                    detail="Session does not exist or does not belong to this user."
                )

            is_active_session, session_status, locked_at, expires_at, last_activity, inactivity_threshold = s_row
            if session_status == "LOCKED" and not allow_locked:
                raise HTTPException(
                    status_code=423,
                    detail="Session is locked due to inactivity. Re-authentication with Secure PIN required."
                )
            if not is_active_session or session_status in ("REVOKED", "EXPIRED"):
                raise HTTPException(
                    status_code=401,
                    detail="Session has been revoked or expired. Please re-authenticate."
                )
            now_utc = datetime.now(timezone.utc)
            exp_dt = _parse_iso_dt(expires_at)
            if exp_dt and exp_dt <= now_utc:
                try:
                    await conn.execute(
                        "UPDATE user_sessions SET is_active = FALSE, session_status = 'EXPIRED' WHERE id = %s",
                        (int(session_id),) if str(session_id).isdigit() else (str(session_id),)
                    )
                    await conn.commit()
                except Exception:
                    pass
                raise HTTPException(
                    status_code=401,
                    detail="Session has expired. Please re-authenticate."
                )

            last_act_dt = _parse_iso_dt(last_activity)
            inactivity_secs = int(inactivity_threshold or 0)
            if not allow_locked and last_act_dt and inactivity_secs > 0 and (now_utc - last_act_dt).total_seconds() > inactivity_secs:
                try:
                    if str(session_id).isdigit():
                        await conn.execute(
                            "UPDATE user_sessions SET session_status = 'LOCKED', locked_at = NOW() WHERE id = %s",
                            (int(session_id),)
                        )
                        await conn.commit()
                except Exception:
                    pass
                raise HTTPException(
                    status_code=423,
                    detail="Session locked due to inactivity timeout. Re-authentication required."
                )

    return {
        "id": valid_user_uuid,
        "email": user_email,
        "role": role,
        "session_id": str(session_id) if session_id else None,
        "jti": token_jti,
        "auth_source": auth_source
    }


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme)
) -> Dict[str, Any]:
    """FastAPI dependency enforcing full active session verification (rejects LOCKED sessions with 423)."""
    return await _authenticate_user_request(request, credentials, allow_locked=False)


async def get_current_user_allow_locked(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme)
) -> Dict[str, Any]:
    """FastAPI dependency for session unlock/logout endpoints that permits LOCKED sessions while still enforcing JWT, JTI, ownership, and expiry."""
    return await _authenticate_user_request(request, credentials, allow_locked=True)


def ensure_owner(requested_user_id: str, current_user: Union[Dict[str, Any], str]) -> None:
    """
    Enforce strict resource authorization.
    Verifies that the requested resource belongs to the current user, or the user possesses admin privileges.
    """
    if isinstance(current_user, dict):
        current_user_id = current_user.get("id", "")
        role = current_user.get("role", "")
        if str(requested_user_id) != str(current_user_id) and role != "admin":
            raise HTTPException(status_code=403, detail="Access denied: You are not authorized to view or modify this resource.")
    else:
        current_user_id = str(current_user)
        if str(requested_user_id) != current_user_id and current_user_id != "admin":
            raise HTTPException(status_code=403, detail="Access denied: You are not authorized to view or modify this resource.")


async def get_current_admin_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Security(bearer_scheme)
) -> Dict[str, Any]:
    """
    FastAPI dependency to authenticate and verify administrative privileges:
    1. Authoritative JWT bearer check: validates jti revocation, admin_sessions DB state (for system admin),
       or queries users table to confirm user has role == 'admin' and active.
    2. Administrative access key header: constant-time comparison against ADMIN_ACCESS_KEY.
    3. Signed Next.js admin_session cookie (HttpOnly HMAC or JWT).
    """
    admin_access_key = clean_env_value(os.getenv("ADMIN_ACCESS_KEY"))
    session_secret = clean_env_value(os.getenv("ADMIN_SESSION_SECRET")) or admin_access_key
    if not session_secret and env_name not in ("production", "prod"):
        session_secret = "adaptive-zero-trust-admin-session-secret-2026"

    # Extract bearer from Authorization header or HttpOnly admin_jwt cookie
    token_candidate = None
    if credentials and credentials.credentials:
        token_candidate = credentials.credentials
    elif request.cookies.get("admin_jwt"):
        token_candidate = request.cookies.get("admin_jwt")

    # 1. Bearer token with authoritative database role & session verification
    if token_candidate:
        try:
            payload = decode_token(token_candidate, expected_type="access")
            token_jti = payload.get("jti")
            if await is_token_jti_revoked(token_jti):
                raise HTTPException(status_code=401, detail="Admin token has been revoked.")

            user_id = payload.get("sub") or payload.get("id")
            user_email = payload.get("email", "")
            session_id = payload.get("sid")
            auth_source = payload.get("_auth_source")

            is_admin = False
            if str(user_id) == "admin" and payload.get("role") == "admin" and auth_source == "adaptive_zero_trust":
                from database import db_manager
                if session_id and str(session_id) != "admin-session":
                    async with db_manager.get_connection() as conn:
                        a_res = await conn.execute(
                            "SELECT is_active, expires_at, token_jti FROM admin_sessions WHERE session_id = %s",
                            (str(session_id),)
                        )
                        a_row = await a_res.fetchone()
                        if not a_row or not a_row[0]:
                            raise HTTPException(status_code=401, detail="Admin session has been revoked or expired.")
                        exp_dt = _parse_iso_dt(a_row[1])
                        if exp_dt and exp_dt <= datetime.now(timezone.utc):
                            raise HTTPException(status_code=401, detail="Admin session has expired.")
                        if token_jti and a_row[2] and str(a_row[2]) != str(token_jti):
                            raise HTTPException(status_code=401, detail="Admin session token mismatch.")
                is_admin = True
            elif user_id:
                try:
                    import uuid as _uuid_mod
                    valid_uid = str(_uuid_mod.UUID(str(user_id)))
                    from database import db_manager
                    async with db_manager.get_connection() as conn:
                        res = await conn.execute(
                            """SELECT role, email, is_active, is_blocked, is_suspended 
                               FROM users WHERE id = %s""",
                            (valid_uid,)
                        )
                        row = await res.fetchone()
                        if row:
                            u_role, db_email, u_active, u_blocked, u_suspended = row
                            if u_role == "admin" and u_active and not u_blocked and not u_suspended:
                                is_admin = True
                                user_email = db_email or user_email
                except Exception:
                    pass

            if is_admin:
                return {
                    "id": str(user_id),
                    "email": user_email or clean_env_value(os.getenv("ADMIN_EMAIL")) or "admin@gateway.internal",
                    "role": "admin",
                    "session_id": str(session_id) if session_id else None,
                    "jti": token_jti,
                    "auth_source": "admin_jwt"
                }
        except HTTPException:
            raise
        except Exception:
            pass

    # 2. X-Admin-Access-Key / X-Admin-Key header (constant-time digest comparison)
    header_key = (request.headers.get("x-admin-access-key") or request.headers.get("x-admin-key") or "").strip()
    header_digest = hashlib.sha256(header_key.encode("utf-8")).digest()
    configured_digest = hashlib.sha256(admin_access_key.encode("utf-8")).digest()
    if header_key and admin_access_key and secrets.compare_digest(header_digest, configured_digest):
        return {
            "id": "admin",
            "email": clean_env_value(os.getenv("ADMIN_EMAIL")) or "admin@gateway.internal",
            "role": "admin",
            "auth_source": "admin_access_key"
        }

    # 3. Signed Next.js admin_session cookie
    cookie_val = request.cookies.get("admin_session")
    if cookie_val and "." in cookie_val and session_secret:
        parts = cookie_val.split(".", 1)
        if len(parts) == 2:
            issued_at_str, provided_sig = parts
            try:
                ts = int(issued_at_str)
                now_ts = datetime.now(timezone.utc).timestamp()
                if 0 <= (now_ts - ts) < 8 * 3600:
                    computed_sig = hmac.new(
                        session_secret.encode("utf-8"),
                        issued_at_str.encode("utf-8"),
                        hashlib.sha256
                    ).hexdigest()
                    if secrets.compare_digest(provided_sig, computed_sig):
                        return {
                            "id": "admin",
                            "email": clean_env_value(os.getenv("ADMIN_EMAIL")) or "admin@gateway.internal",
                            "role": "admin",
                            "auth_source": "admin_session_cookie"
                        }
            except Exception:
                pass

    raise HTTPException(
        status_code=401,
        detail="Admin authentication required. Provide valid admin credentials."
    )

