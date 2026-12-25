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
    """Verify Secure PIN Reset uses purpose-specific SECURE_PIN_RESET email OTP, rejects cross-purpose reuse, revokes sessions, and blocks replay."""
    import re
    from email_service import pin_reset_email_content

    await db_manager.initialize()
    uid = str(uuid.uuid4())
    email = f"pytest_pinrec_{uid[:8]}@example.com"
    pwd = "KeepMyPass#2026"
    old_pin = "739152"
    new_pin = "628491"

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

    captured_emails: list[dict] = []

    async def fake_send_email(
        *, recipient: str, subject: str, text: str, html: str | None = None, from_email: str | None = None
    ):
        captured_emails.append(
            {"recipient": recipient, "subject": subject, "text": text, "html": html, "from_email": from_email}
        )

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            # 1. Fail honestly with 503 when transactional email is unconfigured (Neon Auth shared templates unsupported)
            with patch("main.email_service_configured", return_value=False):
                r_unconf = await client.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert r_unconf.status_code == 503, r_unconf.text
                assert "Secure PIN Reset" in r_unconf.json()["detail"]

            # 2. Dispatch purpose-specific SECURE_PIN_RESET OTP email with exact template and dynamic user name
            with (
                patch("main.email_service_configured", return_value=True),
                patch("email_service.email_service_configured", return_value=True),
                patch("email_service.send_email", side_effect=fake_send_email),
            ):
                r1 = await client.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert r1.status_code == 200, r1.text
                body1 = r1.json()
                assert body1["provider"] == "purpose_specific_email"
                assert body1["purpose"] == "SECURE_PIN_RESET"
                assert len(captured_emails) == 1

                sent = captured_emails[0]
                assert sent["recipient"] == email
                assert sent["subject"] == "Secure PIN Reset Verification Code – Adaptive Zero Trust AI Framework"
                assert "Hello PIN Recovery Tester," in sent["text"]
                assert "reset your Secure PIN for your Adaptive Zero Trust AI Framework account" in sent["text"]
                assert "Enter this verification code on the Secure PIN Reset page to continue resetting your Secure PIN." in sent["text"]
                assert "This code is exclusively for Secure PIN Reset." in sent["text"]
                assert "It is valid for 5 minutes." in sent["text"]
                assert "Adaptive Zero Trust AI Framework Security Team." in sent["text"]
                assert "signing in" not in sent["text"].lower()
                assert "signing in" not in sent["subject"].lower()

                # Resend cooldown must reject immediate repeat request with 429
                r_cooldown = await client.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert r_cooldown.status_code == 429

                # Authenticated cross-user email spoofing must fail with 403
                caller_tok = create_access_token(user_id=uid, email="other_user@example.com", role="operator", session_id=1)
                r_cross = await client.post(
                    "/api/auth/forgot-secure-pin",
                    json={"email": email},
                    headers={"Authorization": f"Bearer {caller_tok}"},
                )
                assert r_cross.status_code == 403

                otp_match = re.search(r"\n\n(\d{6})\n\n", sent["text"])
                assert otp_match is not None, f"6-digit OTP not found in email text: {sent['text']}"
                otp_code = otp_match.group(1)

                # Verify pin_reset_email_content helper directly matches what was sent
                exp_subj, exp_text, _ = pin_reset_email_content(
                    user_name="PIN Recovery Tester", recipient=email, otp=otp_code
                )
                assert sent["subject"] == exp_subj
                assert sent["text"] == exp_text

            # 3. Verify DB stores hashed OTP with SECURE_PIN_RESET purpose and 5-minute expiry (never plaintext OTP)
            async with db_manager.get_connection() as conn:
                row_res = await conn.execute(
                    "SELECT purpose, recovery_code, otp_hash, expires_at, created_at FROM pin_reset_tokens WHERE email = %s AND used_at IS NULL",
                    (email,),
                )
                token_row = await row_res.fetchone()
                assert token_row is not None
                assert token_row[0] == "SECURE_PIN_RESET"
                assert token_row[1] == "HASHED"
                assert token_row[2] and token_row[2] != otp_code
                exp_dt, crt_dt = token_row[3], token_row[4]
                if isinstance(exp_dt, datetime) and isinstance(crt_dt, datetime):
                    exp_utc = exp_dt if exp_dt.tzinfo else exp_dt.replace(tzinfo=timezone.utc)
                    crt_utc = crt_dt if crt_dt.tzinfo else crt_dt.replace(tzinfo=timezone.utc)
                    assert timedelta(minutes=4) <= (exp_utc - crt_utc) <= timedelta(minutes=6)

            # 4. Purpose isolation: Secure PIN Reset OTP cannot be used for sign-in, direct PIN MFA, or password-reset OTP verification
            r_login_with_otp = await client.post("/api/auth/login", json={"email": email, "password": otp_code})
            assert r_login_with_otp.status_code == 401
            r_pin_with_otp = await client.post("/api/auth/verify-secure-pin", json={"email": email, "secret_pin": otp_code})
            assert r_pin_with_otp.status_code == 401
            r_pwd_otp = await client.post("/api/auth/verify-reset-otp", json={"email": email, "otp": otp_code})
            assert r_pwd_otp.status_code == 400

            # 5. Wrong OTP fails verification; valid OTP passes /api/auth/verify-secure-pin-otp
            r_verify_bad = await client.post(
                "/api/auth/verify-secure-pin-otp", json={"email": email, "recovery_code": "000000"}
            )
            assert r_verify_bad.status_code == 400
            r_verify_ok = await client.post(
                "/api/auth/verify-secure-pin-otp", json={"email": email, "recovery_code": otp_code}
            )
            assert r_verify_ok.status_code == 200, r_verify_ok.text
            assert r_verify_ok.json()["status"] == "VERIFIED"
            assert r_verify_ok.json()["purpose"] == "SECURE_PIN_RESET"

            # 6. Complete Secure PIN reset, revoke active sessions, block single-use replay
            r_bad = await client.post(
                "/api/auth/reset-secure-pin",
                json={"email": email, "recovery_code": "000000", "new_secret_pin": new_pin, "confirm_new_secret_pin": new_pin},
            )
            assert r_bad.status_code == 400

            r_ok = await client.post(
                "/api/auth/reset-secure-pin",
                json={"email": email, "recovery_code": otp_code, "new_secret_pin": new_pin, "confirm_new_secret_pin": new_pin},
            )
            assert r_ok.status_code == 200, r_ok.text

            async with db_manager.get_connection() as conn:
                sess_res = await conn.execute(
                    "SELECT is_active, session_status FROM user_sessions WHERE user_id = %s",
                    (uid,),
                )
                sess_row = await sess_res.fetchone()
                assert sess_row is not None
                assert not bool(sess_row[0])
                assert sess_row[1] == "REVOKED"

            # Single-use token replay must fail for both verify and reset
            r_replay_verify = await client.post(
                "/api/auth/verify-secure-pin-otp", json={"email": email, "recovery_code": otp_code}
            )
            assert r_replay_verify.status_code == 400
            r_replay = await client.post(
                "/api/auth/reset-secure-pin",
                json={"email": email, "recovery_code": otp_code, "new_secret_pin": "951753", "confirm_new_secret_pin": "951753"},
            )
            assert r_replay.status_code == 400

            # Existing login password remains untouched; old PIN fails (401) & new PIN works (200)
            r_login = await client.post("/api/auth/login", json={"email": email, "password": pwd})
            assert r_login.status_code == 200
            r_old_pin = await client.post("/api/auth/verify-secure-pin", json={"email": email, "secret_pin": old_pin})
            assert r_old_pin.status_code == 401
            r_new_pin = await client.post("/api/auth/verify-secure-pin", json={"email": email, "secret_pin": new_pin})
            assert r_new_pin.status_code == 200

            # 7. Attempt-limit lockout (PIN_RESET_MAX_ATTEMPTS = 5, isolated from IP rate limit)
            with (
                patch("main.enforce_rate_limit", new=AsyncMock()),
                patch("main.email_service_configured", return_value=True),
                patch("email_service.email_service_configured", return_value=True),
                patch("email_service.send_email", side_effect=fake_send_email),
            ):
                r2 = await client.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert r2.status_code == 200
                for _ in range(4):
                    r_try = await client.post(
                        "/api/auth/verify-secure-pin-otp", json={"email": email, "recovery_code": "000000"}
                    )
                    assert r_try.status_code == 400
                r_lock = await client.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "recovery_code": "000000"}
                )
                assert r_lock.status_code == 429
                assert "Maximum Secure PIN Reset verification attempts exceeded" in r_lock.json()["detail"]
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
