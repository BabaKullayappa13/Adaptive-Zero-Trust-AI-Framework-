"""
Neon Auth Resilience, Diagnostics, PostgreSQL Integration & Auth Flow Tests
Clearly separates:
- Unit & Mocked tests (no external SMTP or fake OTPs)
- Live Neon Auth & Neon PostgreSQL Integration tests
"""

import os
import socket
import ssl
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import jwt
import pytest

backend_dir = str(Path(__file__).resolve().parent.parent / "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from database import db_manager
from main import (
    NEON_AUTH_URL,
    app,
    continuous_orchestrator,
    ml_trainer,
    policy_engine,
)
from neon_network import (
    NeonDNSResolutionError,
    classify_neon_error,
    diagnose_neon_http_endpoint,
    resolve_host,
)
from password_reset import PasswordResetService
from security import SECRET_KEY, ALGORITHM, get_jwks_status, verify_password


# ============================================================================
# 1. UNIT & MOCKED DIAGNOSTIC TESTS
# ============================================================================


def test_neon_error_classification_unit():
    """Verify Neon error categorization covers DNS, SSL, timeout, and HTTP errors without secrets."""
    dns_diag = classify_neon_error(
        NeonDNSResolutionError("ep.neon.tech", "getaddrinfo failed"),
        "https://ep.neon.tech/neondb/auth",
    )
    assert dns_diag["category"] == "dns_resolution"
    assert "DNS resolution failed" in dns_diag["message"]

    ssl_diag = classify_neon_error(ssl.SSLError("certificate verify failed"), "https://ep.neon.tech")
    assert ssl_diag["category"] == "ssl_failure"

    timeout_diag = classify_neon_error(httpx.ConnectTimeout("timed out"), "https://ep.neon.tech")
    assert timeout_diag["category"] == "network_connectivity"

    api_diag = classify_neon_error(RuntimeError("HTTP 502 bad gateway"), "https://ep.neon.tech")
    assert api_diag["category"] == "api_endpoint_failure"


def test_resolve_host_doh_fallback_mocked():
    """Verify resolve_host falls back to DoH when OS DNS raises socket.gaierror (Errno 11001)."""
    test_host = "unit-test-doh-fallback.neon.tech"
    with patch("neon_network.socket.getaddrinfo", side_effect=socket.gaierror(11001, "getaddrinfo failed")), patch(
        "neon_network._query_doh_a_record",
        return_value=("52.220.225.231", 120, "doh_cloudflare"),
    ):
        ip, source = resolve_host(test_host, 443, force_refresh=True)
        assert ip == "52.220.225.231"
        assert source == "doh_cloudflare"


# ============================================================================
# 2. LIVE NEON INTEGRATION TESTS (REAL NETWORK / REAL NEON CLOUD)
# ============================================================================


def test_live_neon_auth_dns_and_ok():
    """[LIVE NEON] Verify Neon Auth hostname resolves and /ok responds HTTP 200."""
    if not NEON_AUTH_URL:
        pytest.skip("NEON_AUTH_URL is not configured")
    diag = diagnose_neon_http_endpoint(NEON_AUTH_URL, path="/ok", timeout=8.0)
    assert diag["configured"] is True
    assert diag["reachable"] is True, f"Neon Auth unreachable: {diag}"
    assert diag["http_status"] == 200
    assert diag["dns_source"] is not None


def test_live_neon_jwks_reachable():
    """[LIVE NEON] Verify Neon Auth JWKS endpoint returns at least 1 active signing key."""
    status = get_jwks_status()
    if not status["configured"]:
        pytest.skip("NEON_AUTH_JWKS_URL is not configured")
    assert status["reachable"] is True, f"JWKS unreachable: {status}"
    assert status["active_keys_count"] >= 1
    assert len(status["key_ids"]) >= 1


@pytest.mark.asyncio
async def test_live_neon_postgres_read_write_roundtrip():
    """[LIVE DB] Verify Neon PostgreSQL (or configured DB) supports authenticated write & readback."""
    await db_manager.initialize()
    health = await db_manager.check_health()
    assert health["connected"] is True

    test_log_id = str(uuid.uuid4())
    async with db_manager.get_connection() as conn:
        try:
            await conn.execute(
                """INSERT INTO audit_logs (id, action_type, status, details, created_at)
                   VALUES (%s, 'INTEGRATION_DB_ROUNDTRIP', 'SUCCESS', %s, NOW())""",
                (test_log_id, {"source": "pytest"}),
            )
            await conn.commit()

            res = await conn.execute(
                "SELECT id, action_type, status FROM audit_logs WHERE id = %s",
                (test_log_id,),
            )
            row = await res.fetchone()
            assert row is not None
            assert str(row[0]) == test_log_id
            assert row[1] == "INTEGRATION_DB_ROUNDTRIP"
            assert row[2] == "SUCCESS"
        finally:
            await conn.execute("DELETE FROM audit_logs WHERE id = %s", (test_log_id,))
            await conn.commit()


# ============================================================================
# 3. API, AUTHENTICATION, SESSION, ZERO TRUST & AI TESTS
# ============================================================================


@pytest.mark.asyncio
async def test_health_endpoints():
    """Verify backend health & diagnostic routes respond cleanly."""
    await db_manager.initialize()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r_main = await client.get("/health")
        assert r_main.status_code == 200
        assert r_main.json()["status"] == "healthy"

        r_db = await client.get("/health/db")
        assert r_db.status_code == 200
        assert r_db.json()["connected"] is True

        r_jwks = await client.get("/health/jwks")
        assert r_jwks.status_code == 200
        assert "jwks_url" in r_jwks.json()

        r_na = await client.get("/health/neon-auth")
        assert r_na.status_code in (200, 503)
        assert "neon_auth" in r_na.json()


@pytest.mark.asyncio
async def test_end_to_end_auth_session_lifecycle_and_logout():
    """
    [MOCKED EXTERNAL NEON HTTP + REAL DB]
    Full flow: Register -> Email OTP Verify -> Password Login (MFA challenge) ->
    PIN Challenge + Session Complete -> /api/auth/me -> /api/auth/refresh ->
    /api/auth/logout -> Refresh blocked after revocation.
    """
    await db_manager.initialize()
    test_email = f"pytest_e2e_{uuid.uuid4().hex[:10]}@example.com"
    test_user_id = str(uuid.uuid4())
    password = "StrongPassword#2026"
    pin = "482917"

    mock_signup_resp = SimpleNamespace(
        status_code=200,
        text="ok",
        json=lambda: {"user": {"id": test_user_id, "email": test_email}},
    )
    mock_otp_resp = SimpleNamespace(
        status_code=200,
        text="ok",
        json=lambda: {"success": True},
    )
    mock_verify_resp = SimpleNamespace(
        status_code=200,
        text="ok",
        json=lambda: {"status": True},
    )

    mock_http_client = MagicMock()
    mock_http_client.post = AsyncMock(side_effect=[mock_signup_resp, mock_verify_resp])
    mock_cm = MagicMock()
    mock_cm.__aenter__ = AsyncMock(return_value=mock_http_client)
    mock_cm.__aexit__ = AsyncMock(return_value=False)

    transport = httpx.ASGITransport(app=app)
    try:
        with patch("main.create_resilient_async_client", return_value=mock_cm):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                # 1. Register
                reg = await client.post(
                    "/api/auth/register",
                    json={
                        "email": test_email,
                        "password": password,
                        "name": "Pytest E2E User",
                        "secret_pin": pin,
                    },
                )
                assert reg.status_code == 200, reg.text
                signup_call = mock_http_client.post.await_args_list[0]
                assert signup_call.args[0].endswith("/sign-up/email")
                # Neon Auth requires an absolute trusted callbackURL and a matching Origin header.
                callback_url = signup_call.kwargs["json"]["callbackURL"]
                assert callback_url.endswith("/login")
                assert signup_call.kwargs["headers"]["Origin"] == callback_url[: -len("/login")]

                # 2. Verify Email OTP (mocked Neon HTTP response, real DB update)
                ver = await client.post(
                    "/api/auth/verify-email",
                    json={"email": test_email, "code": "654321"},
                )
                assert ver.status_code == 200, ver.text
                assert ver.json()["email_verified"] is True

                # 3. Password login -> issues MFA challenge
                login_res = await client.post(
                    "/api/auth/login",
                    json={"email": test_email, "password": password},
                )
                assert login_res.status_code == 200, login_res.text
                login_data = login_res.json()
                assert login_data["status"] == "MFA_REQUIRED"
                challenge_token = login_data["challenge_token"]

                # 4. Complete MFA with Secret PIN -> creates active Zero Trust session & JWT
                mfa_res = await client.post(
                    "/api/auth/login-mfa-complete",
                    json={
                        "email": test_email,
                        "challenge_token": challenge_token,
                        "secret_pin": pin,
                    },
                )
                assert mfa_res.status_code == 200, mfa_res.text
                mfa_data = mfa_res.json()
                access_token = mfa_data["access_token"]
                refresh_token = mfa_data["refresh_token"]
                assert mfa_data["session_id"] is not None

                # 5. Access protected profile endpoint
                me_res = await client.get(
                    "/api/auth/me",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                assert me_res.status_code == 200, me_res.text
                assert me_res.json()["email"] == test_email

                # 6. Refresh token succeeds while session is active
                ref_ok = await client.post(
                    "/api/auth/refresh",
                    json={"refresh_token": refresh_token},
                )
                assert ref_ok.status_code == 200, ref_ok.text
                new_access = ref_ok.json()["access_token"]
                new_refresh = ref_ok.json()["refresh_token"]

                # 7. Logout revokes session
                lo_res = await client.post(
                    "/api/auth/logout",
                    headers={"Authorization": f"Bearer {new_access}"},
                )
                assert lo_res.status_code == 200, lo_res.text

                # 8. Refresh MUST fail once session is revoked
                ref_after = await client.post(
                    "/api/auth/refresh",
                    json={"refresh_token": new_refresh},
                )
                assert ref_after.status_code == 401
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM audit_logs WHERE user_id = %s", (test_user_id,))
            await conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (test_user_id,))
            await conn.execute("DELETE FROM mfa_challenges WHERE user_id = %s", (test_user_id,))
            await conn.execute("DELETE FROM user_devices WHERE user_id = %s", (test_user_id,))
            await conn.execute("DELETE FROM users WHERE id = %s", (test_user_id,))
            await conn.commit()


@pytest.mark.asyncio
async def test_jwt_expiration_and_tamper_rejected():
    """Verify expired or invalidly signed JWTs are rejected by protected API routes."""
    await db_manager.initialize()
    expired_token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "email": "expired@example.com",
            "role": "operator",
            "type": "access",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        SECRET_KEY,
        algorithm=ALGORITHM,
    )
    tampered_token = jwt.encode(
        {
            "sub": str(uuid.uuid4()),
            "email": "tampered@example.com",
            "role": "admin",
            "type": "access",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        "wrong-signing-key",
        algorithm=ALGORITHM,
    )

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r_exp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
        assert r_exp.status_code == 401

        r_bad = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {tampered_token}"})
        assert r_bad.status_code == 401


@pytest.mark.asyncio
async def test_unconfigured_smtp_and_neon_auth_fail_honestly():
    """Verify both forgot-password and forgot-secure-pin require NEON_AUTH_URL (never Resend/SMTP)."""
    await db_manager.initialize()
    transport = httpx.ASGITransport(app=app)
    with patch("main.email_service_configured", return_value=False), patch("main.NEON_AUTH_URL", ""):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r_fp = await client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
            assert r_fp.status_code == 503
            assert "neon auth" in r_fp.json()["detail"].lower()

            r_pin = await client.post("/api/auth/forgot-secure-pin", json={"email": "nobody@example.com"})
            assert r_pin.status_code == 503
            assert "neon auth" in r_pin.json()["detail"].lower()


@pytest.mark.asyncio
async def test_live_neon_auth_password_reset_otp_endpoints():
    """[LIVE NEON AUTH] Verify forgot-password & forgot-secure-pin dispatch Neon Auth OTPs and reject invalid OTPs."""
    await db_manager.initialize()
    transport = httpx.ASGITransport(app=app)
    probe_email = f"live_otp_probe_{uuid.uuid4().hex[:8]}@example.com"
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r_req = await client.post("/api/auth/forgot-password", json={"email": probe_email})
        assert r_req.status_code == 200, r_req.text
        data = r_req.json()
        assert data["provider"] == "neon_auth"
        assert "otp" in data["message"].lower()

        r_bad = await client.post("/api/auth/verify-reset-otp", json={"email": probe_email, "otp": "000000"})
        assert r_bad.status_code == 400
        assert "invalid" in r_bad.json()["detail"].lower()

        # Verify Secure PIN Reset does not require SMTP/Resend and requires a pending recovery session before OTP verification
        with patch("main.email_service_configured", return_value=False):
            r_pin_req = await client.post("/api/auth/forgot-secure-pin", json={"email": probe_email})
            assert r_pin_req.status_code == 200, r_pin_req.text
            pin_data = r_pin_req.json()
            assert pin_data["provider"] == "neon_auth"
            assert pin_data["message"] == "Verification code sent to your registered email."

        r_pin_bad = await client.post(
            "/api/auth/verify-secure-pin-otp", json={"email": probe_email, "otp": "000000"}
        )
        assert r_pin_bad.status_code == 400
        assert "request a new verification code" in r_pin_bad.json()["detail"].lower()

    async with db_manager.get_connection() as conn:
        await conn.execute(
            "DELETE FROM rate_limit_buckets WHERE bucket_key LIKE %s OR bucket_key LIKE %s OR bucket_key LIKE %s",
            ("forgot_pin:%", "reset_pin:%", "pin_recovery:%"),
        )
        await conn.execute(
            "DELETE FROM audit_logs WHERE action_type = 'PASSWORD_RESET_OTP_REQUESTED' AND CAST(details AS TEXT) LIKE %s",
            (f"%{probe_email}%",),
        )
        await conn.commit()


@pytest.mark.asyncio
async def test_neon_auth_otp_password_reset_syncs_hash_and_revokes_sessions():
    """[MOCKED NEON HTTP + REAL DB] Verify OTP request -> OTP check -> reset password -> session revocation -> login with new password."""
    await db_manager.initialize()
    uid = str(uuid.uuid4())
    email = f"pytest_na_reset_{uuid.uuid4().hex[:8]}@example.com"
    old_pwd = "OldNeonPass#2026"
    new_pwd = "NewNeonPass#2026!"
    from security import hash_password

    try:
        async with db_manager.get_connection() as conn:
            await conn.execute(
                """INSERT INTO users (id, email, password_hash, name, email_verified, role, is_active, created_at, updated_at)
                   VALUES (%s, %s, %s, 'Neon OTP Tester', TRUE, 'operator', TRUE, NOW(), NOW())""",
                (uid, email, hash_password(old_pwd)),
            )
            await conn.execute(
                """INSERT INTO user_sessions (user_id, session_token, is_active, session_status, trust_score, risk_score, created_at)
                   VALUES (%s, %s, TRUE, 'ACTIVE', 85.0, 15.0, NOW())""",
                (uid, f"na_reset_sess_{uid[:8]}"),
            )
            await conn.commit()

        mock_ok = SimpleNamespace(status_code=200, text="ok", json=lambda: {"success": True})
        mock_bad_otp = SimpleNamespace(status_code=400, text="Invalid OTP", json=lambda: {"code": "INVALID_OTP", "message": "Invalid OTP"})
        mock_exp_otp = SimpleNamespace(status_code=400, text="OTP expired", json=lambda: {"code": "EXPIRED_OTP", "message": "OTP expired"})

        mock_client = MagicMock()
        mock_client.post = AsyncMock(side_effect=[mock_ok, mock_bad_otp, mock_exp_otp, mock_ok, mock_ok])
        mock_cm = MagicMock()
        mock_cm.__aenter__ = AsyncMock(return_value=mock_client)
        mock_cm.__aexit__ = AsyncMock(return_value=False)

        transport = httpx.ASGITransport(app=app)
        with patch("main.create_resilient_async_client", return_value=mock_cm):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                r1 = await client.post("/api/auth/forgot-password", json={"email": email})
                assert r1.status_code == 200
                assert "123456" not in r1.text

                r_bad = await client.post("/api/auth/verify-reset-otp", json={"email": email, "otp": "111111"})
                assert r_bad.status_code == 400

                r_exp = await client.post("/api/auth/verify-reset-otp", json={"email": email, "otp": "222222"})
                assert r_exp.status_code == 400
                assert "expired" in r_exp.json()["detail"].lower()

                r_ok = await client.post("/api/auth/verify-reset-otp", json={"email": email, "otp": "654321"})
                assert r_ok.status_code == 200 and r_ok.json()["verified"] is True

                r_reset = await client.post(
                    "/api/auth/reset-password",
                    json={"email": email, "otp": "654321", "new_password": new_pwd},
                )
                assert r_reset.status_code == 200

        # Active sessions revoked, old password rejected, new password accepted
        async with db_manager.get_connection() as conn:
            s_row = await (await conn.execute("SELECT is_active, session_status FROM user_sessions WHERE user_id = %s", (uid,))).fetchone()
            assert bool(s_row[0]) is False
            assert s_row[1] == "REVOKED"

        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            old_login = await client.post("/api/auth/login", json={"email": email, "password": old_pwd})
            assert old_login.status_code == 401
            new_login = await client.post("/api/auth/login", json={"email": email, "password": new_pwd})
            assert new_login.status_code == 200
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM audit_logs WHERE user_id = %s OR CAST(details AS TEXT) LIKE %s", (uid, f"%{email}%"))
            await conn.execute("DELETE FROM mfa_challenges WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()


@pytest.mark.asyncio
async def test_password_reset_service_mocked_smtp():
    """[MOCKED SMTP + REAL DB] Verify password reset token generation, consumption, and password update."""
    await db_manager.initialize()
    uid = str(uuid.uuid4())
    email = f"pytest_pwreset_{uuid.uuid4().hex[:8]}@zerotrust.test"
    from security import hash_password

    try:
        async with db_manager.get_connection() as conn:
            await conn.execute(
                """INSERT INTO users (id, email, password_hash, name, email_verified, role, created_at, updated_at)
                   VALUES (%s, %s, %s, 'Reset Tester', TRUE, 'operator', NOW(), NOW())""",
                (uid, email, hash_password("OldPassword#123")),
            )
            await conn.commit()

        svc = PasswordResetService(db_manager.get_connection)
        with patch("password_reset.email_service_configured", return_value=True), patch(
            "password_reset.send_password_reset_email", new=AsyncMock(return_value=None)
        ):
            token, returned_uid = await svc.generate_reset_token(email)
            assert token is not None
            assert str(returned_uid) == uid

        verified_uid = await svc.verify_reset_token(email, token)
        assert verified_uid == uid

        did_reset = await svc.reset_password(email, token, "NewPassword#456")
        assert did_reset is True

        # Token must be single-use
        assert await svc.verify_reset_token(email, token) is None

        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT password_hash FROM users WHERE id = %s", (uid,))).fetchone()
            assert verify_password("NewPassword#456", row[0])
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM password_reset_tokens WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()


@pytest.mark.asyncio
async def test_zero_trust_risk_and_policy_evaluation():
    """Verify ML behavioral anomaly model and Zero Trust policy engine respond consistently."""
    await db_manager.initialize()
    assert ml_trainer is not None

    policies = await policy_engine.get_active_policies()
    assert len(policies) >= 1
    policy_id = policies[0]["policy_id"]
    uid = str(uuid.uuid4())
    from security import hash_password

    try:
        async with db_manager.get_connection() as conn:
            await conn.execute(
                """INSERT INTO users (id, email, password_hash, name, email_verified, role, created_at, updated_at)
                   VALUES (%s, %s, %s, 'Policy Tester', TRUE, 'operator', NOW(), NOW())""",
                (uid, f"pytest_policy_{uid[:8]}@example.com", hash_password("PolicyPass#123")),
            )
            await conn.commit()

        normal_res = await policy_engine.evaluate_policy(
            user_id=uid,
            policy_id=policy_id,
            context={"risk_score": 18.0, "trust_score": 82.0, "behavior_score": 85.0, "is_new_device": False},
        )
        high_res = await policy_engine.evaluate_policy(
            user_id=uid,
            policy_id=policy_id,
            context={"risk_score": 88.0, "trust_score": 12.0, "behavior_score": 25.0, "is_new_device": True},
        )
        assert normal_res["decision"] == "ALLOW"
        assert high_res["decision"] in ("RESTRICT", "STEP_UP_MFA")
        assert len(high_res["triggered_rules"]) >= 1
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM policy_evaluations WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()
