"""Password reset service"""

import secrets
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple

from email_service import EmailDeliveryError, email_service_configured, send_password_reset_email

class PasswordResetService:
    """Handle password reset flow"""

    def __init__(self, db_connect):
        self.db_connect = db_connect

    async def generate_reset_token(self, email: str) -> Optional[Tuple[str, str]]:
        """Generate password reset token for email"""
        if not email_service_configured():
            raise EmailDeliveryError("Email service is not configured")
        email_clean = email.strip().lower()
        try:
            async with self.db_connect() as conn:
                # Find user by email
                result = await conn.execute(
                    "SELECT id FROM users WHERE email = %s",
                    (email_clean,)
                )
                user = await result.fetchone()
                
                if not user:
                    # Return fake token to prevent email enumeration
                    return secrets.token_urlsafe(32), None
                
                user_id = user[0]
                
                # Generate reset token
                token = secrets.token_urlsafe(32)
                token_hash = hashlib.sha256(token.encode()).hexdigest()
                now_utc = datetime.now(timezone.utc)
                expires_at = now_utc + timedelta(hours=1)
                
                # Expired requests no longer count as active; remove them before
                # inserting the new token protected by the unique active index.
                await conn.execute(
                    "DELETE FROM password_reset_tokens WHERE user_id = %s AND used_at IS NULL AND expires_at <= NOW()",
                    (user_id,),
                )
                await conn.execute(
                    """INSERT INTO password_reset_tokens
                       (user_id, token_hash, expires_at, created_at)
                       VALUES (%s, %s, %s, %s)""",
                    (user_id, token_hash, expires_at, now_utc)
                )
                await conn.commit()

                try:
                    await send_password_reset_email(recipient=email.strip().lower(), token=token)
                except EmailDeliveryError:
                    # Clean up undelivered token and propagate explicit delivery error
                    await conn.execute("DELETE FROM password_reset_tokens WHERE token_hash = %s", (token_hash,))
                    await conn.commit()
                    print("[v0] EMAIL_OTP_FAILED purpose=PASSWORD_RESET")
                    raise

                print("[v0] EMAIL_OTP_SENT purpose=PASSWORD_RESET")
                return token, user_id
        except EmailDeliveryError:
            raise
        except Exception as e:
            print(f"[v0] Password reset error: {e}")
            return None, None

    async def verify_reset_token(self, email: str, token: str) -> Optional[str]:
        """Verify password reset token and return user_id if valid"""
        email_clean = email.strip().lower()
        try:
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            
            async with self.db_connect() as conn:
                # Find user by email
                result = await conn.execute(
                    "SELECT id FROM users WHERE email = %s",
                    (email_clean,)
                )
                user = await result.fetchone()
                
                if not user:
                    return None
                
                user_id = user[0]
                
                # Find valid reset token
                result = await conn.execute(
                    """SELECT user_id, expires_at FROM password_reset_tokens
                       WHERE user_id = %s AND token_hash = %s 
                       AND used_at IS NULL
                       ORDER BY created_at DESC LIMIT 1""",
                    (user_id, token_hash)
                )
                token_record = await result.fetchone()
                if token_record:
                    from datetime import datetime as _dt, timezone as _tz
                    exp_raw = token_record[1]
                    exp_dt = _dt.fromisoformat(exp_raw.replace("Z", "+00:00")) if isinstance(exp_raw, str) else exp_raw
                    if exp_dt is not None:
                        if exp_dt.tzinfo is None:
                            exp_dt = exp_dt.replace(tzinfo=_tz.utc)
                        if exp_dt <= _dt.now(_tz.utc):
                            token_record = None
                
                if token_record:
                    return str(user_id)
                
                return None
        except Exception as e:
            print(f"[v0] Token verification error: {e}")
            return None

    async def reset_password(self, email: str, token: str, new_password: str) -> bool:
        """Reset user password"""
        email_clean = email.strip().lower()
        try:
            from security import hash_password
            
            token_hash = hashlib.sha256(token.encode()).hexdigest()
            password_hash = hash_password(new_password)
            
            async with self.db_connect() as conn:
                # Find user by email
                result = await conn.execute(
                    "SELECT id FROM users WHERE email = %s",
                    (email_clean,)
                )
                user = await result.fetchone()
                
                if not user:
                    return False
                
                user_id = user[0]
                
                # Find valid reset token
                result = await conn.execute(
                    """SELECT id, expires_at FROM password_reset_tokens
                       WHERE user_id = %s AND token_hash = %s 
                       AND used_at IS NULL
                       ORDER BY created_at DESC LIMIT 1""",
                    (user_id, token_hash)
                )
                token_record = await result.fetchone()
                if token_record:
                    from datetime import datetime as _dt, timezone as _tz
                    exp_raw = token_record[1]
                    exp_dt = _dt.fromisoformat(exp_raw.replace("Z", "+00:00")) if isinstance(exp_raw, str) else exp_raw
                    if exp_dt is not None:
                        if exp_dt.tzinfo is None:
                            exp_dt = exp_dt.replace(tzinfo=_tz.utc)
                        if exp_dt <= _dt.now(_tz.utc):
                            token_record = None
                
                if not token_record:
                    return False
                
                # Update password
                await conn.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (password_hash, user_id)
                )
                
                # Consume the token and revoke existing sessions atomically so a
                # password reset always requires a fresh authentication.
                await conn.execute(
                    "UPDATE password_reset_tokens SET used_at = NOW() WHERE id = %s",
                    (token_record[0],)
                )
                await conn.execute(
                    "UPDATE auth_sessions SET revoked_at = NOW() WHERE user_id = %s AND revoked_at IS NULL",
                    (user_id,),
                )
                try:
                    await conn.execute(
                        "UPDATE user_sessions SET is_active = FALSE, session_status = 'REVOKED' WHERE user_id = %s AND is_active = TRUE",
                        (user_id,),
                    )
                except Exception:
                    pass
                await conn.commit()
                return True
        except Exception as e:
            print(f"[v0] Password reset error: {e}")
            return False
