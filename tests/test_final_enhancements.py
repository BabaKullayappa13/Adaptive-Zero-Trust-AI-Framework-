import json
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database import db_manager
from main import app
from security import (
    create_access_token,
    hash_password,
    hash_secret_pin,
    validate_password_strength,
    validate_secure_pin_strength,
)


def test_strong_password_and_strict_six_digit_pin_validators():
    """Verify mandatory strong password complexity rules and strict 6-digit numeric PIN validation."""
    # Missing uppercase
    assert validate_password_strength("strong#123")[0] is False
    # Missing lowercase
    assert validate_password_strength("STRONG#123")[0] is False
    # Missing number
    assert validate_password_strength("StrongPass#!")[0] is False
    # Missing special character
    assert validate_password_strength("StrongPass123")[0] is False
    # Too short (< 8)
    assert validate_password_strength("Ab1!xyz")[0] is False
    # Valid strong password
    assert validate_password_strength("StrongPass#2026")[0] is True

    # PIN must be strictly 6 numeric digits
    assert validate_secure_pin_strength("4927")[0] is False
    assert validate_secure_pin_strength("4927158")[0] is False
    assert validate_secure_pin_strength("49a715")[0] is False
    assert validate_secure_pin_strength("123456")[0] is False
    assert validate_secure_pin_strength("111111")[0] is False
    assert validate_secure_pin_strength("849271")[0] is True


@pytest.mark.asyncio
async def test_session_lock_423_unlock_resume_and_logout():
    """Verify locked session returns 423 on protected APIs, rejects bad PIN, unlocks on valid 6-digit PIN, and permits logout while locked."""
    await db_manager.initialize()
    uid = str(uuid.uuid4())
    email = f"pytest_lock_{uid[:8]}@example.com"
    pin = "849271"
    pwd = "StrongLock#2026"
    sid = None

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users
               (id, email, password_hash, pin_hash, name, role, is_active, email_verified, secure_pin_configured, mfa_enabled)
               VALUES (%s, %s, %s, %s, 'Lock Tester', 'operator', TRUE, TRUE, TRUE, TRUE)""",
            (uid, email, hash_password(pwd), hash_secret_pin(pin)),
        )
        await conn.execute(
            """INSERT INTO user_sessions
               (user_id, session_token, session_status, is_active, trust_score, expires_at, created_at, last_activity, inactivity_threshold_seconds)
               VALUES (%s, %s, 'ACTIVE', TRUE, 88.0, %s, NOW(), NOW(), 600)""",
            (uid, f"lock_tok_{uid[:8]}", datetime.now(timezone.utc) + timedelta(hours=2)),
        )
        s_row = await (await conn.execute("SELECT id FROM user_sessions WHERE user_id = %s", (uid,))).fetchone()
        sid = int(s_row[0])
        await conn.commit()

    token = create_access_token(user_id=uid, email=email, role="operator", session_id=str(sid))
    headers = {"Authorization": f"Bearer {token}"}

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Active session succeeds
            r_active = await client.get("/api/auth/me", headers=headers)
            assert r_active.status_code == 200

            # 2. Lock session -> protected API returns 423
            r_lock = await client.post("/api/session/lock", json={"session_id": sid, "reason": "inactivity"}, headers=headers)
            assert r_lock.status_code == 200
            r_blocked = await client.get("/api/auth/me", headers=headers)
            assert r_blocked.status_code == 423

            # 3. Unlock rejects non-6-digit PIN (400) and wrong 6-digit PIN (401)
            r_short = await client.post("/api/session/unlock", json={"session_id": sid, "secret_pin": "8492"}, headers=headers)
            assert r_short.status_code == 400
            r_wrong = await client.post("/api/session/unlock", json={"session_id": sid, "secret_pin": "998877"}, headers=headers)
            assert r_wrong.status_code == 401

            # 4. Valid 6-digit PIN unlocks and restores protected access
            r_unlock = await client.post("/api/session/unlock", json={"session_id": sid, "secret_pin": pin}, headers=headers)
            assert r_unlock.status_code == 200, r_unlock.text
            assert r_unlock.json()["unlocked"] is True
            r_resumed = await client.get("/api/auth/me", headers=headers)
            assert r_resumed.status_code == 200

            # 5. Re-lock and verify Sign Out (/api/auth/logout) also works cleanly from LOCKED state
            await client.post("/api/session/lock", json={"session_id": sid, "reason": "inactivity"}, headers=headers)
            r_logout = await client.post("/api/auth/logout", headers=headers)
            assert r_logout.status_code == 200
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM audit_logs WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()


@pytest.mark.asyncio
async def test_neon_auth_pin_recovery_flow_and_password_preservation():
    """Verify Secure PIN Reset reuses Neon Auth Sign-In OTP without Resend/SMTP, establishes server-side session, enforces single-use, and preserves login password."""
    await db_manager.initialize()
    uid = str(uuid.uuid4())
    email = f"pytest_pinrec_{uid[:8]}@example.com"
    pwd = "KeepMyPass#2026"
    old_pin = "739152"
    new_pin = "628491"
    expected_otp = "482917"

    async with db_manager.get_connection() as conn:
        await conn.execute(
            "DELETE FROM rate_limit_buckets WHERE bucket_key LIKE %s OR bucket_key LIKE %s",
            ("forgot_pin:%", "reset_pin:%"),
        )
        await conn.execute(
            """INSERT INTO users
               (id, email, password_hash, pin_hash, name, role, is_active, email_verified, secure_pin_configured, mfa_enabled)
               VALUES (%s, %s, %s, %s, 'PIN Recovery Tester', 'operator', TRUE, TRUE, TRUE, TRUE)""",
            (uid, email, hash_password(pwd), hash_secret_pin(old_pin)),
        )
        await conn.execute(
            """INSERT INTO user_sessions (user_id, session_token, is_active, session_status, trust_score, risk_score, created_at)
               VALUES (%s, %s, TRUE, 'ACTIVE', 85.0, 15.0, NOW())""",
            (uid, f"pin_rec_sess_{uid[:8]}"),
        )
        await conn.commit()

    neon_calls: list[tuple[str, dict]] = []

    class FakeNeonClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, exc_type, exc, tb):
            return False

        async def post(self, url: str, json: dict | None = None, headers: dict | None = None):
            payload = json or {}
            neon_calls.append((url, payload))
            if url.endswith("/email-otp/send-verification-otp"):
                assert payload.get("type") == "sign-in"
                return httpx.Response(200, json={"success": True})
            if url.endswith("/sign-in/email-otp"):
                otp_val = str(payload.get("otp") or "")
                if otp_val == "999999":
                    return httpx.Response(400, json={"code": "OTP_EXPIRED", "message": "OTP expired"})
                if otp_val != expected_otp:
                    return httpx.Response(400, json={"code": "INVALID_OTP", "message": "Invalid OTP"})
                return httpx.Response(
                    200,
                    json={"token": "neon-session-tok", "user": {"id": uid, "email": email, "emailVerified": True}},
                )
            return httpx.Response(404, json={"message": "unexpected"})

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Works cleanly even when Resend/SMTP are completely unconfigured
            with (
                patch("main.email_service_configured", return_value=False),
                patch("main.NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
                patch("main.create_resilient_async_client", return_value=FakeNeonClient()),
            ):
                r1 = await client.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert r1.status_code == 200, r1.text
                body1 = r1.json()
                assert body1["provider"] == "neon_auth"
                assert body1["purpose"] == "sign-in"
                assert body1["message"] == "Verification code sent to your registered email."
                assert len(neon_calls) == 1
                assert neon_calls[0][1] == {"email": email, "type": "sign-in"}

                # Resend cooldown blocks immediate repeated OTP request (429)
                r_cooldown = await client.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert r_cooldown.status_code == 429

                # Authenticated cross-user email spoofing fails with 403
                caller_tok = create_access_token(user_id=uid, email="other_user@example.com", role="operator", session_id=1)
                r_cross = await client.post(
                    "/api/auth/forgot-secure-pin",
                    json={"email": email},
                    headers={"Authorization": f"Bearer {caller_tok}"},
                )
                assert r_cross.status_code == 403

            # 2. Unverified client cannot call reset-secure-pin without valid verified session (401)
            r_unverified = await client.post(
                "/api/auth/reset-secure-pin",
                json={"email": email, "new_secret_pin": new_pin, "confirm_new_secret_pin": new_pin},
            )
            assert r_unverified.status_code == 401
            assert r_unverified.json()["detail"] == "Authentication failed. Please verify your identity again."

            # 3. Verify Sign-In OTP: invalid OTP -> 400, expired OTP -> 400, valid OTP -> 200 + HttpOnly pin_reset_session cookie
            with (
                patch("main.NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
                patch("main.create_resilient_async_client", side_effect=lambda **kwargs: FakeNeonClient()),
            ):
                r_bad_otp = await client.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "otp": "000000"}
                )
                assert r_bad_otp.status_code == 400
                assert r_bad_otp.json()["detail"] == "Invalid verification code. Please try again."

                r_exp_otp = await client.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "otp": "999999"}
                )
                assert r_exp_otp.status_code == 400
                assert r_exp_otp.json()["detail"] == "Verification code expired. Please request a new code."

                r_ok_otp = await client.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "otp": expected_otp}
                )
                assert r_ok_otp.status_code == 200, r_ok_otp.text
                assert r_ok_otp.json()["status"] == "VERIFIED"
                assert r_ok_otp.json()["message"] == "Identity verified. Create your new Secure PIN."
                assert "pin_reset_session" in r_ok_otp.cookies

            # 4. Prevent updating another user's PIN using the verified session
            r_wrong_user = await client.post(
                "/api/auth/reset-secure-pin",
                json={"email": "victim@example.com", "new_secret_pin": new_pin, "confirm_new_secret_pin": new_pin},
            )
            assert r_wrong_user.status_code == 403

            # Weak PIN rejected while keeping session usable for correction
            r_weak = await client.post(
                "/api/auth/reset-secure-pin",
                json={"new_secret_pin": "123456", "confirm_new_secret_pin": "123456"},
            )
            assert r_weak.status_code == 400

            # 5. Valid PIN reset succeeds, consumes session, revokes active sessions
            saved_cookie = client.cookies.get("pin_reset_session")
            assert saved_cookie
            r_reset = await client.post(
                "/api/auth/reset-secure-pin",
                json={"new_secret_pin": new_pin, "confirm_new_secret_pin": new_pin},
            )
            assert r_reset.status_code == 200, r_reset.text
            assert r_reset.json()["message"] == "Your Secure PIN has been reset successfully."

            async with db_manager.get_connection() as conn:
                sess_res = await conn.execute(
                    "SELECT is_active, session_status FROM user_sessions WHERE user_id = %s",
                    (uid,),
                )
                sess_row = await sess_res.fetchone()
                assert sess_row is not None
                assert not bool(sess_row[0])
                assert sess_row[1] == "REVOKED"

            # 6. Replay of already-used pin_reset_session cookie must fail (401)
            r_replay = await client.post(
                "/api/auth/reset-secure-pin",
                json={"new_secret_pin": "951753", "confirm_new_secret_pin": "951753"},
                cookies={"pin_reset_session": saved_cookie},
            )
            assert r_replay.status_code == 401

            # 7. Existing password preserved; old PIN fails (401) and new PIN succeeds (200)
            r_login = await client.post("/api/auth/login", json={"email": email, "password": pwd})
            assert r_login.status_code == 200
            r_old_pin = await client.post("/api/auth/verify-secure-pin", json={"email": email, "secret_pin": old_pin})
            assert r_old_pin.status_code == 401
            r_new_pin = await client.post("/api/auth/verify-secure-pin", json={"email": email, "secret_pin": new_pin})
            assert r_new_pin.status_code == 200
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute(
                "DELETE FROM rate_limit_buckets WHERE bucket_key LIKE %s OR bucket_key LIKE %s",
                ("forgot_pin:%", "reset_pin:%"),
            )
            await conn.execute("DELETE FROM pin_reset_tokens WHERE email = %s", (email,))
            await conn.execute("DELETE FROM audit_logs WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM mfa_challenges WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()


@pytest.mark.asyncio
async def test_admin_policy_crud_audit_email_and_sessions_search_sorting():
    """Verify admin policy PUT/DELETE, audit user_email enrichment, and active sessions search + numeric ordering."""
    await db_manager.initialize()
    admin_key = (os.getenv("ADMIN_ACCESS_KEY") or "").strip()
    assert admin_key, "ADMIN_ACCESS_KEY must be set in test environment"
    admin_headers = {"X-Admin-Access-Key": admin_key}

    uid = str(uuid.uuid4())
    email = f"pytest_admsearch_{uid[:8]}@example.com"
    policy_name = f"Pytest Policy {uid[:6]}"
    updated_name = f"Pytest Policy Updated {uid[:6]}"
    created_pid = None

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users (id, email, password_hash, name, role, is_active, email_verified)
               VALUES (%s, %s, %s, 'Alpha Session User', 'operator', TRUE, TRUE)""",
            (uid, email, hash_password("StrongPass#2026")),
        )
        await conn.execute(
            """INSERT INTO user_sessions (user_id, session_token, is_active, session_status, trust_score, risk_score, created_at)
               VALUES (%s, %s, TRUE, 'ACTIVE', 82.0, 18.0, NOW())""",
            (uid, f"adm_s1_{uid[:8]}"),
        )
        await conn.execute(
            """INSERT INTO user_sessions (user_id, session_token, is_active, session_status, trust_score, risk_score, created_at)
               VALUES (%s, %s, TRUE, 'ACTIVE', 80.0, 20.0, NOW())""",
            (uid, f"adm_s2_{uid[:8]}"),
        )
        await conn.execute(
            """INSERT INTO audit_logs (id, user_id, action_type, status, risk_level, trust_level, details, created_at)
               VALUES (%s, %s, 'LOGIN_SUCCESS', 'SUCCESS', 'LOW', 'TRUSTED', %s, NOW())""",
            (str(uuid.uuid4()), uid, json.dumps({"reason": "mfa_verified"})),
        )
        await conn.commit()

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r_adm_login = await client.post("/api/admin/login", json={"key": admin_key})
            assert r_adm_login.status_code == 200, r_adm_login.text
            admin_bearer = r_adm_login.json()["access_token"]
            admin_bearer_headers = {"Authorization": f"Bearer {admin_bearer}"}

            # 1. Policy Create -> Read -> Update -> Delete (and reject unauthenticated PUT/DELETE)
            r_unauth = await client.delete("/api/policies/999999")
            assert r_unauth.status_code == 401

            r_create = await client.post(
                "/api/policies",
                json={"name": policy_name, "description": "Initial policy", "policy_type": "adaptive_mfa", "priority": 15},
                headers=admin_bearer_headers,
            )
            assert r_create.status_code == 200, r_create.text

            r_list = await client.get("/api/policies/active?include_disabled=true", headers=admin_bearer_headers)
            assert r_list.status_code == 200
            matched = [p for p in r_list.json() if p["name"] == policy_name]
            assert len(matched) == 1
            created_pid = matched[0]["policy_id"]

            r_upd = await client.put(
                f"/api/policies/{created_pid}",
                json={"name": updated_name, "description": "Edited description", "policy_type": "continuous_auth", "priority": 5, "enabled": False},
                headers=admin_bearer_headers,
            )
            assert r_upd.status_code == 200, r_upd.text

            r_list_all = await client.get("/api/policies/active?include_disabled=true", headers=admin_bearer_headers)
            upd_row = [p for p in r_list_all.json() if p["policy_id"] == created_pid][0]
            assert upd_row["name"] == updated_name
            assert upd_row["enabled"] is False

            r_del = await client.delete(f"/api/policies/{created_pid}", headers=admin_bearer_headers)
            assert r_del.status_code == 200, r_del.text
            created_pid = None

            # 2. Admin Audit Logs includes user_email from LEFT JOIN users
            r_audit = await client.get("/api/audit/logs?limit=50&time_range=1d", headers=admin_bearer_headers)
            assert r_audit.status_code == 200
            own_logs = [a for a in r_audit.json() if a.get("user_id") == uid]
            assert own_logs and own_logs[0]["user_email"] == email

            # 3. Admin Sessions Search (by email, username, user_id, session_id) and numerical ordering
            r_sess = await client.get(f"/api/admin/sessions?search={email}&sort_order=asc", headers=admin_headers)
            assert r_sess.status_code == 200
            rows = r_sess.json()
            assert len(rows) == 2
            assert rows[0]["session_id"] < rows[1]["session_id"]
            assert rows[0]["user_name"] == "Alpha Session User"

            r_by_id = await client.get(f"/api/admin/sessions?search={rows[1]['session_id']}", headers=admin_headers)
            assert any(r["session_id"] == rows[1]["session_id"] for r in r_by_id.json())

            # 4. Admin PDF Activity Statement & Plain-English Formatting (no raw JSON in PDF or CSV)
            from pdf_report import format_audit_reason_en

            sample_en = format_audit_reason_en(
                "POLICY_EVALUATION",
                raw_details={"reason": "risk_score_low", "trust_status": "healthy"},
            )
            assert sample_en == (
                "Normal risk level (0.0/100) and healthy trust score (100.0/100). "
                "The user satisfies Zero-Trust security requirements."
            )

            r_pdf = await client.get(
                f"/api/admin/reports/activity-statement?period=day&format=pdf&user_id={uid}",
                headers=admin_bearer_headers,
            )
            assert r_pdf.status_code == 200, r_pdf.text
            assert r_pdf.headers.get("content-type", "").startswith("application/pdf")
            assert r_pdf.content.startswith(b"%PDF-")

            r_csv = await client.get(
                f"/api/admin/reports/activity-statement?period=day&format=csv&user_id={uid}",
                headers=admin_bearer_headers,
            )
            assert r_csv.status_code == 200, r_csv.text
            assert '{"reason"' not in r_csv.text

            # 5. User Profile GET & PUT returns registration date, permissions, and persists updates
            u_tok = create_access_token(uid, email, "operator", session_id=rows[0]["session_id"])
            u_headers = {"Authorization": f"Bearer {u_tok}"}
            r_prof = await client.get("/api/user/profile", headers=u_headers)
            assert r_prof.status_code == 200, r_prof.text
            prof_body = r_prof.json()
            assert prof_body["email"] == email
            assert "created_at" in prof_body
            assert isinstance(prof_body.get("permissions"), list) and len(prof_body["permissions"]) > 0

            r_prof_upd = await client.put(
                "/api/user/profile",
                json={"name": "Updated Alpha User"},
                headers=u_headers,
            )
            assert r_prof_upd.status_code == 200, r_prof_upd.text
            r_prof_after = await client.get("/api/user/profile", headers=u_headers)
            assert r_prof_after.json()["name"] == "Updated Alpha User"

            r_devs = await client.get("/api/user/devices", headers=u_headers)
            assert r_devs.status_code == 200, r_devs.text
    finally:
        async with db_manager.get_connection() as conn:
            if created_pid is not None:
                await conn.execute("DELETE FROM trust_policies WHERE id = %s", (created_pid,))
            await conn.execute("DELETE FROM audit_logs WHERE user_id = %s OR CAST(details AS TEXT) LIKE %s", (uid, f"%{uid[:6]}%"))
            await conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()


def test_ml_model_five_status_conditions_and_loading():
    """Verify MLModelTrainer distinguishes Trained, Training, Untrained, Training Failed, and Model Unavailable cleanly."""
    from ml_model_training import MLModelTrainer

    trainer = MLModelTrainer()
    # 1. Real trained model artifacts on disk load cleanly
    s_trained = trainer.get_model_status_summary()
    assert s_trained["model_status"] == "trained"
    assert s_trained["model_status_label"] == "Trained"
    assert s_trained["training_accuracy"] is not None
    assert s_trained["validation_accuracy"] is not None
    assert "Loaded & Verified" in s_trained["model_loading_status"]

    # Real prediction via trained network & behavioral models
    import numpy as np
    beh = trainer.predict_anomaly(np.array([3.5, 0.05, 450.0, 300.0, 12.0, 8.0, 5.0, 90.0, 5.0]))
    assert "anomaly_score" in beh and beh.get("model_status") != "MODEL_UNAVAILABLE"
    net = trainer.predict_network_threat(np.zeros(78, dtype=np.float64))
    assert "predicted_label" in net and net.get("model_status") != "MODEL_UNAVAILABLE"

    # 2. Training in progress
    orig_status = trainer.training_status
    orig_net = trainer.network_model
    try:
        trainer.training_status = "training"
        assert trainer.get_model_status_summary()["model_status"] == "training"
        assert trainer.get_model_status_summary()["model_status_label"] == "Training"

        # 3. Training failed
        trainer.training_status = "training_failed"
        trainer.training_error = "Simulated dataset missing error"
        s_fail = trainer.get_model_status_summary()
        assert s_fail["model_status"] == "training_failed"
        assert s_fail["model_status_label"] == "Training Failed"
        assert "Simulated dataset missing error" in (s_fail["training_error"] or "")

        # 4. Model Unavailable (artifact file exists on disk, but failed to load into memory)
        trainer.training_status = "model_unavailable"
        trainer.network_model = None
        s_unavail = trainer.get_model_status_summary()
        assert s_unavail["model_status"] == "model_unavailable"
        assert s_unavail["model_status_label"] == "Model Unavailable"
    finally:
        trainer.training_status = orig_status
        trainer.training_error = None
        trainer.network_model = orig_net


def test_ml_model_untrained_state_when_artifacts_missing(tmp_path):
    """Verify MLModelTrainer reports Untrained when no best_model.joblib artifact exists in model_dir."""
    from ml_model_training import MLModelTrainer

    fresh_trainer = MLModelTrainer(model_dir=str(tmp_path / "empty_models"))
    summary = fresh_trainer.get_model_status_summary()
    assert summary["model_status"] == "untrained"
    assert summary["model_status_label"] == "Untrained"


@pytest.mark.asyncio
async def test_admin_sessions_risk_level_and_ip_status_search():
    """Verify /api/admin/sessions includes risk_level and searches across IP address and session status."""
    await db_manager.initialize()
    admin_key = (os.getenv("ADMIN_ACCESS_KEY") or "").strip()
    assert admin_key, "ADMIN_ACCESS_KEY must be set in test environment"
    admin_headers = {"X-Admin-Access-Key": admin_key}

    uid = str(uuid.uuid4())
    email = f"pytest_risk_sess_{uid[:8]}@example.com"
    test_ip = "198.51.100.77"
    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users
               (id, email, password_hash, pin_hash, name, role, is_active, email_verified, secure_pin_configured, mfa_enabled)
               VALUES (%s, %s, %s, %s, 'Risk Search Tester', 'operator', TRUE, TRUE, TRUE, TRUE)""",
            (uid, email, hash_password("StrongRisk#2026"), hash_secret_pin("849271")),
        )
        await conn.execute(
            """INSERT INTO user_sessions
               (user_id, session_token, is_active, session_status, trust_score, risk_score, ip_address, created_at)
               VALUES (%s, %s, TRUE, 'RESTRICTED', 42.0, 82.0, %s, NOW())""",
            (uid, f"risk_sess_{uid[:8]}", test_ip),
        )
        await conn.commit()

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            r_ip = await client.get(f"/api/admin/sessions?search={test_ip}", headers=admin_headers)
            assert r_ip.status_code == 200
            rows = r_ip.json()
            assert any(r["ip_address"] == test_ip and r["risk_level"] == "CRITICAL" for r in rows)

            r_stat = await client.get("/api/admin/sessions?search=RESTRICTED", headers=admin_headers)
            assert r_stat.status_code == 200
            assert any(r["email"] == email and r["session_status"] == "RESTRICTED" for r in r_stat.json())
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM user_sessions WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()
