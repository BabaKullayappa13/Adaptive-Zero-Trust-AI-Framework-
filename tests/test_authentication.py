"""
Authentication, Token Validation, Secret PIN, and Neon Auth JWKS Tests
"""

import sys
import uuid
from pathlib import Path
import pytest
from datetime import timedelta

backend_dir = str(Path(__file__).resolve().parent.parent / "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from security import (
    hash_password, verify_password,
    hash_secret_pin, verify_secret_pin,
    create_access_token, decode_token,
    get_jwks_status
)


def test_password_hashing():
    """Verify Argon2 / Bcrypt password hashing and verification"""
    password = "ZeroTrustSecurity2026!#"
    pwd_hash = hash_password(password)
    assert pwd_hash != password
    assert verify_password(password, pwd_hash) is True
    assert verify_password("WrongPassword!", pwd_hash) is False


def test_secret_pin_hashing():
    """Verify 6-digit Secret PIN hashing and constant-time verification"""
    pin = "854921"
    pin_hash = hash_secret_pin(pin)
    assert pin_hash != pin
    assert verify_secret_pin(pin, pin_hash) is True
    assert verify_secret_pin("123456", pin_hash) is False


def test_jwt_creation_and_decoding():
    """Verify internal HMAC HS256 token generation and decoding"""
    user_id = str(uuid.uuid4())
    token = create_access_token(
        user_id=user_id,
        email="operator@zerotrust.cloud",
        role="admin",
        expires_delta=timedelta(minutes=30)
    )
    assert isinstance(token, str)
    assert len(token) > 20

    decoded = decode_token(token)
    assert decoded is not None
    assert decoded["sub"] == user_id
    assert decoded["role"] == "admin"
    assert decoded["email"] == "operator@zerotrust.cloud"


def test_neon_jwks_status():
    """Verify Neon Auth JWKS status endpoint reports configuration cleanly"""
    status = get_jwks_status()
    assert "jwks_url" in status
    assert "configured" in status
    assert "algorithm" in status
    assert status["algorithm"] == "RS256"


@pytest.mark.asyncio
async def test_webauthn_endpoints_removed_404():
    """Verify that all WebAuthn/Passkey routes have been strictly removed and return 404"""
    import httpx
    from main import app
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Registration options
        r1 = await client.post("/api/auth/webauthn/register/options", json={})
        assert r1.status_code == 404, f"Expected 404, got {r1.status_code}"

        # Login options
        r2 = await client.post("/api/auth/webauthn/login/options", json={})
        assert r2.status_code == 404, f"Expected 404, got {r2.status_code}"

        # Login verify
        r3 = await client.post("/api/auth/webauthn/login/verify", json={})
        assert r3.status_code == 404, f"Expected 404, got {r3.status_code}"

        # Credentials list
        r4 = await client.get("/api/auth/webauthn/credentials")
        assert r4.status_code == 404, f"Expected 404, got {r4.status_code}"


@pytest.mark.asyncio
async def test_admin_single_session_revocation():
    """Verify admin can revoke a single active Zero Trust session immediately"""
    import httpx
    import secrets
    from main import app
    from database import db_manager
    async with db_manager.get_connection() as conn:
        test_uid = str(uuid.uuid4())
        session_token = secrets.token_hex(32)
        # Create test user
        await conn.execute(
            """INSERT INTO users (id, email, password_hash, role, is_active, email_verified, created_at)
               VALUES (%s, %s, %s, 'operator', TRUE, TRUE, NOW())""",
            (test_uid, f"test-{test_uid[:8]}@zerotrust.com", hash_password("TestPassword123!"))
        )
        # Create test session
        await conn.execute(
            """INSERT INTO user_sessions (user_id, session_token, trust_score, risk_score, is_active, session_status, created_at)
               VALUES (%s, %s, 85.0, 15.0, TRUE, 'ACTIVE', NOW()) RETURNING id""",
            (test_uid, session_token)
        )
        s_id = (await (await conn.execute("SELECT id FROM user_sessions WHERE user_id = %s ORDER BY id DESC LIMIT 1", (test_uid,))).fetchone())[0]
        await conn.commit()

    admin_token = create_access_token(user_id="admin", email="admin@zerotrust.cloud", role="admin")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Revoke single session
        resp = await client.post(
            f"/api/admin/sessions/{s_id}/revoke",
            headers={"Authorization": f"Bearer {admin_token}"}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "SUCCESS"

    async with db_manager.get_connection() as conn:
        # Verify session is now inactive and REVOKED in DB
        s_chk = await conn.execute("SELECT is_active, session_status FROM user_sessions WHERE id = %s", (s_id,))
        s_row = await s_chk.fetchone()
        assert s_row[0] is False or s_row[0] == 0
        assert s_row[1] == "REVOKED"


@pytest.mark.asyncio
async def test_unverified_email_login_rejection():
    """Verify unverified users are strictly blocked with 403 on login"""
    import httpx
    from main import app
    from database import db_manager
    test_uid = str(uuid.uuid4())
    unverified_email = f"unverified-{test_uid[:8]}@zerotrust.com"

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users (id, email, password_hash, role, is_active, email_verified, created_at)
               VALUES (%s, %s, %s, 'operator', TRUE, FALSE, NOW())""",
            (test_uid, unverified_email, hash_password("ValidPassword123!"))
        )
        await conn.commit()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/api/auth/login", json={
            "email": unverified_email,
            "password": "ValidPassword123!"
        })
        assert resp.status_code == 403
        data = resp.json()
        assert data.get("email_verified") is False or "verified" in data.get("detail", "").lower()


@pytest.mark.asyncio
async def test_login_ai_evaluation_isolation_forest_pipeline():
    """Verify login MFA completion executes Isolation Forest ML evaluation, generates real scores, and persists to xai_decision_records"""
    import httpx
    import json
    from main import app
    from database import db_manager

    test_uid = str(uuid.uuid4())
    test_email = f"ai-eval-{test_uid[:8]}@zerotrust.com"
    raw_pin = "741852"

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users 
               (id, email, password_hash, pin_hash, role, is_active, email_verified, secure_pin_configured, created_at)
               VALUES (%s, %s, %s, %s, 'operator', TRUE, TRUE, TRUE, NOW())""",
            (test_uid, test_email, hash_password("SecurePassword2026!"), hash_secret_pin(raw_pin))
        )
        await conn.commit()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Step 1: Submit credentials to initiate MFA challenge
        login_res = await client.post("/api/auth/login", json={
            "email": test_email,
            "password": "SecurePassword2026!"
        })
        assert login_res.status_code == 200
        l_data = login_res.json()
        assert l_data["status"] == "MFA_REQUIRED"
        challenge_token = l_data["challenge_token"]

        # Step 2: Complete MFA with Secure PIN and behavioral telemetry snapshot
        telemetry = {
            "keystroke_speed": 4.2,
            "keystroke_variance": 0.05,
            "mouse_speed": 380.0,
            "mouse_distance": 220.0,
            "click_count": 4,
            "scroll_count": 2,
            "idle_seconds": 1
        }
        complete_res = await client.post("/api/auth/login-mfa-complete", json={
            "email": test_email,
            "challenge_token": challenge_token,
            "secret_pin": raw_pin,
            "telemetry": telemetry
        })
        assert complete_res.status_code == 200
        c_data = complete_res.json()
        assert c_data["status"] == "SUCCESS"
        assert "access_token" in c_data
        assert "refresh_token" in c_data
        assert "session_id" in c_data

        # Verify genuine AI evaluation payload
        evaluation = c_data.get("evaluation")
        assert evaluation is not None
        assert "status" in evaluation
        assert "ai_anomaly_status" in evaluation
        assert "model_status" in evaluation
        assert "trust_score" in evaluation
        assert "risk_score" in evaluation
        assert "reasons" in evaluation
        assert len(evaluation["reasons"]) > 0

        # Step 3: Check database persistence in xai_decision_records
        sid = c_data["session_id"]
        async with db_manager.get_connection() as conn:
            x_res = await conn.execute(
                "SELECT session_id, model_version, prediction, decision, explanation FROM xai_decision_records WHERE session_id = %s",
                (sid,)
            )
            x_row = await x_res.fetchone()
            assert x_row is not None
            assert x_row[0] == sid
            assert x_row[3] in ("ALLOW", "CHALLENGE", "STEP_UP", "DENY")
            # Explanation must be valid JSON / JSONB
            explanation_val = x_row[4]
            if isinstance(explanation_val, str):
                explanation_val = json.loads(explanation_val)
            assert "summary" in explanation_val or "reasons" in explanation_val


@pytest.mark.asyncio
async def test_security_recalculate_no_prior_session():
    """Verify /api/security/recalculate creates a fallback session for Neon-authenticated user with no prior local session"""
    import httpx
    from unittest.mock import patch
    from main import app
    from database import db_manager

    await db_manager.initialize()
    test_uid = str(uuid.uuid4())
    test_email = f"recalc-{test_uid[:8]}@zerotrust.com"

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users (id, email, password_hash, role, is_active, email_verified, created_at)
               VALUES (%s, %s, %s, 'operator', TRUE, TRUE, NOW())""",
            (test_uid, test_email, hash_password("PasswordRecalc123!"))
        )
        await conn.commit()

    transport = httpx.ASGITransport(app=app)
    with patch(
        "security.decode_token",
        return_value={"sub": test_uid, "email": test_email, "role": "operator", "type": "access", "_auth_source": "neon_auth_jwks"},
    ):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post(
                "/api/security/recalculate",
                headers={"Authorization": "Bearer neon-jwks-test-token"},
                json={"user_id": test_uid}
            )
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "SUCCESS"
            assert "decision" in data
            assert "trust_score" in data
            assert "risk_score" in data
            assert "user_explanation" in data
            assert "feature_importance" in data
            assert len(data["feature_importance"]) > 0


@pytest.mark.asyncio
async def test_auth_refresh_token_rotation():
    """Verify single-use refresh token rotation against a real session and rejection of missing/replayed tokens"""
    import httpx
    from main import app
    from database import db_manager
    from security import create_refresh_token

    await db_manager.initialize()
    test_uid = str(uuid.uuid4())
    test_email = f"refresh-{test_uid[:8]}@zerotrust.com"

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users (id, email, password_hash, role, is_active, email_verified, created_at)
               VALUES (%s, %s, %s, 'operator', TRUE, TRUE, NOW())""",
            (test_uid, test_email, hash_password("RefreshPassword123!"))
        )
        s_res = await conn.execute(
            """INSERT INTO user_sessions (user_id, session_token, is_active, session_status, trust_score, risk_score, created_at)
               VALUES (%s, %s, TRUE, 'ACTIVE', 80.0, 20.0, NOW()) RETURNING id""",
            (test_uid, f"refresh_sess_{test_uid[:8]}")
        )
        sid = str((await s_res.fetchone())[0])
        await conn.commit()

    valid_refresh = create_refresh_token(user_id=test_uid, session_id=sid)
    missing_sess_refresh = create_refresh_token(user_id=test_uid, session_id="999999")

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Valid refresh against active owned session
        res = await client.post("/api/auth/refresh", json={"refresh_token": valid_refresh})
        assert res.status_code == 200
        r_data = res.json()
        assert "access_token" in r_data
        assert "refresh_token" in r_data

        # Replay of old rotated refresh token MUST be rejected
        replay_res = await client.post("/api/auth/refresh", json={"refresh_token": valid_refresh})
        assert replay_res.status_code == 401

        # Missing / non-existent session MUST be rejected
        missing_res = await client.post("/api/auth/refresh", json={"refresh_token": missing_sess_refresh})
        assert missing_res.status_code == 401

        # Invalid token rejection
        bad_res = await client.post("/api/auth/refresh", json={"refresh_token": "invalid.corrupt.token"})
        assert bad_res.status_code == 401


@pytest.mark.asyncio
async def test_pin_setup_token_15min_expiry_and_fresh_recovery():
    """Verify 15-min PIN_SETUP token parity, expired rejection, fresh token request, and single-use revocation"""
    import httpx
    from datetime import datetime, timedelta, timezone
    from main import app
    from database import db_manager
    from security import create_challenge_token, decode_token

    await db_manager.initialize()
    test_uid = str(uuid.uuid4())
    test_email = f"pinsetup-{test_uid[:8]}@zerotrust.com"
    test_pwd = "StrongPinSetupPwd#2026"

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users
               (id, email, password_hash, name, role, is_active, email_verified, email_verified_at, secure_pin_configured, created_at)
               VALUES (%s, %s, %s, 'Pin Test Operator', 'operator', TRUE, TRUE, NOW(), FALSE, NOW())""",
            (test_uid, test_email, hash_password(test_pwd)),
        )
        await conn.commit()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Login Step 1 issues a dedicated 15-minute PIN_SETUP token separate from 5-min MFA challenge_token
        login_res = await client.post("/api/auth/login", json={"email": test_email, "password": test_pwd})
        assert login_res.status_code == 200
        l_data = login_res.json()
        assert l_data["status"] == "MFA_REQUIRED"
        assert l_data["secure_pin_configured"] is False
        assert l_data["pin_setup_expires_in_seconds"] == 900
        assert l_data["pin_enrollment_eligible"] is True
        first_setup_tok = l_data["pin_setup_token"]
        assert first_setup_tok and first_setup_tok != l_data["challenge_token"]

        decoded_setup = decode_token(first_setup_tok, expected_type="challenge")
        assert decoded_setup["challenge_type"] == "PIN_SETUP"
        assert int(decoded_setup["exp"] - decoded_setup["iat"]) == 900

        # 2. Expired PIN_SETUP token must return explicit 401 expiry message
        expired_cid = str(uuid.uuid4())
        expired_dt = datetime.now(timezone.utc) - timedelta(minutes=2)
        async with db_manager.get_connection() as conn:
            await conn.execute(
                """INSERT INTO mfa_challenges
                   (id, user_id, challenge_type, expires_at, attempt_count, max_attempts, status, created_at)
                   VALUES (%s, %s, 'PIN_SETUP', %s, 0, 5, 'PENDING', NOW())""",
                (expired_cid, test_uid, expired_dt),
            )
            await conn.commit()

        expired_tok = create_challenge_token(
            user_id=test_uid,
            email=test_email,
            challenge_id=expired_cid,
            challenge_type="PIN_SETUP",
            expires_delta=timedelta(minutes=-2),
        )
        exp_res = await client.post(
            "/api/auth/setup-secure-pin",
            json={
                "email": test_email,
                "secret_pin": "849271",
                "confirm_pin": "849271",
                "challenge_token": expired_tok,
            },
        )
        assert exp_res.status_code == 401
        assert "expired" in exp_res.json()["detail"].lower()

        # 3. Wrong password cannot request a fresh PIN setup token
        bad_req = await client.post(
            "/api/auth/request-pin-setup-token",
            json={"email": test_email, "password": "WrongPassword!123"},
        )
        assert bad_req.status_code == 401

        # 4. Valid password issues fresh 15-min token and revokes the previous pending setup token
        fresh_req = await client.post(
            "/api/auth/request-pin-setup-token",
            json={"email": test_email, "password": test_pwd},
        )
        assert fresh_req.status_code == 200
        fresh_data = fresh_req.json()
        assert fresh_data["pin_setup_expires_in_seconds"] == 900
        fresh_tok = fresh_data["pin_setup_token"]
        assert fresh_tok

        # Replay of superseded first setup token is rejected
        superseded_res = await client.post(
            "/api/auth/setup-secure-pin",
            json={
                "email": test_email,
                "secret_pin": "849271",
                "confirm_pin": "849271",
                "challenge_token": first_setup_tok,
            },
        )
        assert superseded_res.status_code == 401

        # 5. Fresh token completes setup cleanly, and cannot be replayed afterward
        ok_res = await client.post(
            "/api/auth/setup-secure-pin",
            json={
                "email": test_email,
                "secret_pin": "849271",
                "confirm_pin": "849271",
                "challenge_token": fresh_tok,
            },
        )
        assert ok_res.status_code == 200
        assert ok_res.json()["secure_pin_configured"] is True

        replay_ok = await client.post(
            "/api/auth/setup-secure-pin",
            json={
                "email": test_email,
                "secret_pin": "951753",
                "confirm_pin": "951753",
                "challenge_token": fresh_tok,
            },
        )
        assert replay_ok.status_code in (400, 401)


@pytest.mark.asyncio
async def test_pin_enrollment_six_month_window_and_mfa_expiry():
    """Verify 6-month (180-day) PIN enrollment eligibility window and login-mfa-complete expiry rejection"""
    import httpx
    from datetime import datetime, timedelta, timezone
    from main import app
    from database import db_manager
    from security import create_challenge_token

    await db_manager.initialize()
    test_uid = str(uuid.uuid4())
    test_email = f"window180-{test_uid[:8]}@zerotrust.com"
    test_pwd = "WindowSixMonthPwd#2026"
    day_179 = datetime.now(timezone.utc) - timedelta(days=179)

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users
               (id, email, password_hash, name, role, is_active, email_verified, email_verified_at, secure_pin_configured, created_at)
               VALUES (%s, %s, %s, 'Window User', 'operator', TRUE, TRUE, %s, FALSE, %s)""",
            (test_uid, test_email, hash_password(test_pwd), day_179, day_179),
        )
        await conn.commit()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Day 179: still inside 6-month enrollment window
        st_179 = await client.get(f"/api/auth/secure-pin-status?email={test_email}")
        assert st_179.status_code == 200
        assert st_179.json()["pin_enrollment_eligible"] is True

        req_179 = await client.post(
            "/api/auth/request-pin-setup-token",
            json={"email": test_email, "password": test_pwd},
        )
        assert req_179.status_code == 200

        # Day 181: outside 6-month enrollment window -> rejected with 403
        day_181 = datetime.now(timezone.utc) - timedelta(days=181)
        async with db_manager.get_connection() as conn:
            await conn.execute(
                "UPDATE users SET email_verified_at = %s, created_at = %s WHERE id = %s",
                (day_181, day_181, test_uid),
            )
            await conn.commit()

        st_181 = await client.get(f"/api/auth/secure-pin-status?email={test_email}")
        assert st_181.status_code == 200
        assert st_181.json()["pin_enrollment_eligible"] is False

        req_181 = await client.post(
            "/api/auth/request-pin-setup-token",
            json={"email": test_email, "password": test_pwd},
        )
        assert req_181.status_code == 403

        # Verify login-mfa-complete rejects DB-expired MFA challenges
        exp_cid = str(uuid.uuid4())
        async with db_manager.get_connection() as conn:
            await conn.execute(
                """INSERT INTO mfa_challenges
                   (id, user_id, challenge_type, expires_at, attempt_count, max_attempts, status, created_at)
                   VALUES (%s, %s, 'MFA_SECURE_PIN', %s, 0, 5, 'PENDING', NOW())""",
                (exp_cid, test_uid, datetime.now(timezone.utc) - timedelta(minutes=1)),
            )
            await conn.commit()

        valid_jwt_exp_db = create_challenge_token(
            user_id=test_uid,
            email=test_email,
            challenge_id=exp_cid,
            challenge_type="MFA_SECURE_PIN",
        )
        mfa_res = await client.post(
            "/api/auth/login-mfa-complete",
            json={"email": test_email, "challenge_token": valid_jwt_exp_db, "secret_pin": "849271"},
        )
        assert mfa_res.status_code == 401


@pytest.mark.asyncio
async def test_user_audit_activities_isolation_and_scope():
    """Verify GET /api/audit/logs?scope=user returns only caller's personal user activities"""
    import httpx
    from main import app
    from database import db_manager
    from security import create_access_token

    await db_manager.initialize()
    u1_id = str(uuid.uuid4())
    u2_id = str(uuid.uuid4())
    u1_email = f"audit1-{u1_id[:8]}@zerotrust.com"
    u2_email = f"audit2-{u2_id[:8]}@zerotrust.com"
    s1_tok = f"audit_s1_{uuid.uuid4().hex}"
    s2_tok = f"audit_s2_{uuid.uuid4().hex}"

    async with db_manager.get_connection() as conn:
        for uid, eml, st in ((u1_id, u1_email, s1_tok), (u2_id, u2_email, s2_tok)):
            await conn.execute(
                """INSERT INTO users (id, email, password_hash, role, is_active, email_verified, created_at)
                   VALUES (%s, %s, %s, 'operator', TRUE, TRUE, NOW())""",
                (uid, eml, hash_password("AuditIsoPwd#2026")),
            )
        r1 = await conn.execute(
            """INSERT INTO user_sessions (user_id, session_token, is_active, session_status, trust_score, risk_score, created_at)
               VALUES (%s, %s, TRUE, 'ACTIVE', 90.0, 10.0, NOW()) RETURNING id""",
            (u1_id, s1_tok),
        )
        sid1 = str((await r1.fetchone())[0])
        r2 = await conn.execute(
            """INSERT INTO user_sessions (user_id, session_token, is_active, session_status, trust_score, risk_score, created_at)
               VALUES (%s, %s, TRUE, 'ACTIVE', 90.0, 10.0, NOW()) RETURNING id""",
            (u2_id, s2_tok),
        )
        sid2 = str((await r2.fetchone())[0])

        # Personal user event, excluded ADMIN_ event, and other user's event
        await conn.execute(
            """INSERT INTO audit_logs (id, user_id, action_type, status, risk_level, trust_level, created_at)
               VALUES (%s, %s, 'LOGIN_SUCCESS_MFA_COMPLETED', 'SUCCESS', 'LOW', 'TRUSTED', NOW())""",
            (str(uuid.uuid4()), u1_id),
        )
        await conn.execute(
            """INSERT INTO audit_logs (id, user_id, action_type, status, risk_level, trust_level, created_at)
               VALUES (%s, %s, 'ADMIN_USER_SUSPENDED', 'SUCCESS', 'LOW', 'TRUSTED', NOW())""",
            (str(uuid.uuid4()), u1_id),
        )
        await conn.execute(
            """INSERT INTO audit_logs (id, user_id, action_type, status, risk_level, trust_level, created_at)
               VALUES (%s, %s, 'PASSWORD_RESET_SUCCESS', 'SUCCESS', 'LOW', 'TRUSTED', NOW())""",
            (str(uuid.uuid4()), u2_id),
        )
        await conn.commit()

    tok1 = create_access_token(user_id=u1_id, email=u1_email, role="operator", session_id=sid1)
    transport = httpx.ASGITransport(app=app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            res = await client.get("/api/audit/logs?scope=user&time_range=1d", headers={"Authorization": f"Bearer {tok1}"})
            assert res.status_code == 200
            rows = res.json()
            actions = [r["action_type"] for r in rows]
            assert "LOGIN_SUCCESS_MFA_COMPLETED" in actions
            assert "ADMIN_USER_SUSPENDED" not in actions
            assert all(r["user_id"] == u1_id for r in rows)

            # Cross-user IDOR denied
            idor_res = await client.get(f"/api/audit/logs/{u2_id}?scope=user", headers={"Authorization": f"Bearer {tok1}"})
            assert idor_res.status_code == 403
    finally:
        async with db_manager.get_connection() as conn:
            for uid in (u1_id, u2_id):
                await conn.execute("DELETE FROM audit_logs WHERE user_id = %s", (uid,))
                await conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (uid,))
                await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()
