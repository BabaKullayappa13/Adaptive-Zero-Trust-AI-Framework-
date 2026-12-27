import sys
import uuid
from pathlib import Path

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main
from database import db_manager
from env_config import normalize_origin, validate_callback_url
from rate_limiter import rate_limiter
from security import hash_password, hash_secret_pin

PASSWORD = "RecoveryPass#2026"


class RecordingNeonClient:
    def __init__(self, handler):
        self._handler = handler
        self.calls: list[tuple[str, dict, dict]] = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url: str, json=None, headers=None):
        payload = json or {}
        self.calls.append((url, payload, headers or {}))
        return self._handler(url, payload, headers or {})


def _neon_client(handler):
    client = RecordingNeonClient(handler)
    return client


async def _insert_verified_user(conn, email: str) -> str:
    uid = str(uuid.uuid4())
    await conn.execute(
        """INSERT INTO users (id, email, password_hash, pin_hash, name, email_verified, role, is_active, created_at, updated_at)
           VALUES (%s, %s, %s, %s, 'Recovery Tester', TRUE, 'operator', TRUE, NOW(), NOW())""",
        (uid, email, hash_password(PASSWORD), hash_secret_pin("482917")),
    )
    await conn.commit()
    return uid


async def _cleanup(email: str | None = None):
    async with db_manager.get_connection() as conn:
        if email:
            await conn.execute("DELETE FROM pin_reset_tokens WHERE email = %s", (email,))
            await conn.execute("DELETE FROM audit_logs WHERE CAST(details AS TEXT) LIKE %s", (f"%{email}%",))
            await conn.execute("DELETE FROM users WHERE email = %s", (email,))
        await conn.execute(
            """DELETE FROM rate_limit_buckets
               WHERE bucket_key LIKE %s OR bucket_key LIKE %s OR bucket_key LIKE %s OR bucket_key LIKE %s
                  OR bucket_key LIKE %s OR bucket_key LIKE %s""",
            ("forgot_pin:%", "reset_pin:%", "pin_recovery:%", "register:%", "resend_verify:%", "verify_email:%"),
        )
        await conn.commit()


def test_callback_url_and_origin_validation_rules():
    assert normalize_origin("https://App.Example.com/") == "https://app.example.com"
    assert normalize_origin("https://app.example.com/path") == ""
    assert normalize_origin("javascript:alert(1)") == ""

    allowed = ["https://app.example.com"]
    valid, reason = validate_callback_url("https://app.example.com/verify-email", allowed, "/verify-email")
    assert valid == "https://app.example.com/verify-email"
    assert reason == ""

    for bad in (
        "https://evil.example.com/verify-email",
        "https://app.example.com.evil.example/verify-email",
        "https://user:pass@app.example.com/verify-email",
        "http://app.example.com/other-route",
        "/verify-email",
        "javascript:alert(1)",
        "https://app.example.com/verify-email#fragment",
        "https://app.example.com/verify-\nemail",
        "https://app.example.com/verify-email with-space",
    ):
        normalized, failure = validate_callback_url(bad, allowed, "/verify-email")
        assert normalized is None, bad
        assert failure, bad


@pytest.mark.asyncio
async def test_registration_validates_callback_url_and_omits_it_for_otp_flow():
    await db_manager.initialize()
    email_invalid = f"pytest_cb_bad_{uuid.uuid4().hex[:8]}@example.com"
    email_valid = f"pytest_cb_ok_{uuid.uuid4().hex[:8]}@example.com"
    email_plain = f"pytest_cb_plain_{uuid.uuid4().hex[:8]}@example.com"
    neon_uid = str(uuid.uuid4())
    neon_calls: list[tuple[str, dict, dict]] = []

    def handler(url, payload, headers):
        neon_calls.append((url, payload, headers))
        return httpx.Response(200, json={"user": {"id": neon_uid, "email": payload.get("email")}})

    client = RecordingNeonClient(handler)
    transport = httpx.ASGITransport(app=main.app)
    await _cleanup()

    try:
        with (
            patch_main("ALLOWED_ORIGINS", ["https://app.example.com"]),
            patch_main("FRONTEND_URL", "https://app.example.com"),
            patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
            patch_main("create_resilient_async_client", lambda **kwargs: client),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                bad = await api.post(
                    "/api/auth/register",
                    json={
                        "email": email_invalid,
                        "password": PASSWORD,
                        "name": "Callback Bad",
                        "callback_url": "https://evil.example.com/verify-email",
                    },
                )
                assert bad.status_code == 400
                assert "Invalid callback URL" in bad.json()["detail"]
                assert neon_calls == []

                valid = await api.post(
                    "/api/auth/register",
                    json={
                        "email": email_valid,
                        "password": PASSWORD,
                        "name": "Callback Valid",
                        "callback_url": "https://app.example.com/verify-email",
                    },
                )
                assert valid.status_code == 200, valid.text
                assert len(neon_calls) == 1
                url, payload, headers = neon_calls[0]
                assert url.endswith("/sign-up/email")
                assert payload["callbackURL"] == "https://app.example.com/verify-email"
                assert "Origin" not in headers
                assert valid.json()["verification_route"] == "/verify-email"

                plain = await api.post(
                    "/api/auth/register",
                    json={"email": email_plain, "password": PASSWORD, "name": "No Callback"},
                )
                assert plain.status_code == 200, plain.text
                assert len(neon_calls) == 2
                _, payload_plain, headers_plain = neon_calls[1]
                assert "callbackURL" not in payload_plain
                assert "Origin" not in headers_plain
    finally:
        await _cleanup(email_invalid)
        await _cleanup(email_valid)
        await _cleanup(email_plain)


def patch_main(name: str, value):
    from unittest.mock import patch

    return patch.object(main, name, value)


@pytest.mark.asyncio
async def test_recovery_otp_cooldown_only_after_success_and_duplicate_guard():
    await db_manager.initialize()
    await _cleanup()
    email = f"pytest_cooldown_{uuid.uuid4().hex[:8]}@example.com"
    async with db_manager.get_connection() as conn:
        await _insert_verified_user(conn, email)

    failing = _neon_client(lambda url, payload, headers: httpx.Response(500, json={"message": "upstream error"}))
    succeeding = _neon_client(lambda url, payload, headers: httpx.Response(200, json={"success": True}))
    transport = httpx.ASGITransport(app=main.app)

    try:
        with patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                with patch_main("create_resilient_async_client", lambda **kwargs: failing):
                    failed = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                    assert failed.status_code == 502
                    assert "invalid verification code" not in failed.text.lower()

                # A failed dispatch must not consume the 30-second cooldown or block a retry.
                async with db_manager.get_connection() as conn:
                    active = await (await conn.execute(
                        "SELECT COUNT(*) FROM pin_reset_tokens WHERE email = %s AND used_at IS NULL",
                        (email,),
                    )).fetchone()
                    assert active[0] == 0

                with patch_main("create_resilient_async_client", lambda **kwargs: succeeding):
                    ok = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                    assert ok.status_code == 200, ok.text
                    assert ok.json()["purpose"] == "forget-password"
                    assert ok.json()["cooldown_seconds"] == 30
                    assert "pin_recovery_session" in ok.cookies

                    immediate = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                    assert immediate.status_code == 429
                    detail = immediate.json()["detail"]
                    assert "wait" in detail.lower()
                    assert "invalid verification code" not in detail.lower()
                    assert immediate.headers.get("retry-after")

                    # In-flight guard prevents overlapping duplicate dispatches.
                    cooldown_key = f"pin_recovery:cooldown:{email}"
                    await rate_limiter.clear_cooldown(cooldown_key)
                    inflight_key = f"pin_recovery:inflight:{email}"
                    acquired, _ = await rate_limiter.acquire_cooldown(inflight_key, 20)
                    assert acquired
                    try:
                        overlapping = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                        assert overlapping.status_code == 429
                        assert "already being sent" in overlapping.json()["detail"].lower()
                    finally:
                        await rate_limiter.clear_cooldown(inflight_key)

        assert succeeding.calls
        for url, payload, headers in succeeding.calls:
            assert url.endswith("/email-otp/request-password-reset")
            assert payload == {"email": email}
            assert "Origin" not in headers
            assert "send-verification-otp" not in url
            assert "sign-in/email-otp" not in url
            assert "check-verification-otp" not in url
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_recovery_otp_verification_binds_session_and_rejects_replay():
    await db_manager.initialize()
    await _cleanup()
    email = f"pytest_otp_flow_{uuid.uuid4().hex[:8]}@example.com"
    async with db_manager.get_connection() as conn:
        await _insert_verified_user(conn, email)

    def handler(url, payload, headers):
        if url.endswith("/email-otp/request-password-reset"):
            return httpx.Response(200, json={"success": True})
        if url.endswith("/email-otp/check-verification-otp"):
            assert payload.get("type") == "forget-password"
            otp = payload.get("otp")
            if otp == "111111":
                return httpx.Response(400, json={"code": "INVALID_OTP", "message": "Invalid OTP"})
            if otp == "333333":
                return httpx.Response(
                    429,
                    json={"code": "TOO_MANY_ATTEMPTS", "message": "Too many attempts"},
                    headers={"Retry-After": "20"},
                )
            if otp == "654321":
                return httpx.Response(200, json={"success": True})
            return httpx.Response(400, json={"code": "INVALID_OTP", "message": "Invalid OTP"})
        return httpx.Response(404, json={"message": "unexpected"})

    neon = _neon_client(handler)
    transport = httpx.ASGITransport(app=main.app)
    try:
        with (
            patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
            patch_main("create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                # No pending recovery session -> cannot verify an OTP directly.
                no_session = await api.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "otp": "654321"}
                )
                assert no_session.status_code == 400
                assert "request a new verification code" in no_session.json()["detail"].lower()
                assert not any("check-verification-otp" in c[0] for c in neon.calls)

                sent = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert sent.status_code == 200
                pending_cookie = sent.cookies.get("pin_recovery_session")
                assert pending_cookie

                invalid = await api.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "otp": "111111"}
                )
                assert invalid.status_code == 400
                assert invalid.json()["detail"] == "Invalid verification code. Please try again."

                limited = await api.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "otp": "333333"}
                )
                assert limited.status_code == 429
                assert "invalid verification code" not in limited.json()["detail"].lower()
                assert limited.headers.get("retry-after") == "20"

                verified = await api.post(
                    "/api/auth/verify-secure-pin-otp", json={"email": email, "otp": "654321"}
                )
                assert verified.status_code == 200, verified.text
                assert verified.json()["status"] == "VERIFIED"
                assert verified.json()["verified"] is True
                assert "pin_reset_session" in verified.cookies
                assert "pin_recovery_session" not in verified.cookies

                # Replaying the consumed pending recovery cookie cannot mint a second reset session.
                replay = await api.post(
                    "/api/auth/verify-secure-pin-otp",
                    json={"email": email, "otp": "654321"},
                    cookies={"pin_recovery_session": pending_cookie},
                )
                assert replay.status_code == 400
                assert "request a new verification code" in replay.json()["detail"].lower()

                reset = await api.post(
                    "/api/auth/reset-secure-pin",
                    json={"new_secret_pin": "739154", "confirm_new_secret_pin": "739154"},
                )
                assert reset.status_code == 200, reset.text
                assert reset.json()["purpose"] == "forget-password"
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_recovery_otp_new_request_invalidates_previous_and_expiry_and_attempt_cap():
    await db_manager.initialize()
    await _cleanup()
    email = f"pytest_otp_rules_{uuid.uuid4().hex[:8]}@example.com"
    async with db_manager.get_connection() as conn:
        await _insert_verified_user(conn, email)

    def handler(url, payload, headers):
        if url.endswith("/email-otp/request-password-reset"):
            return httpx.Response(200, json={"success": True})
        if url.endswith("/email-otp/check-verification-otp"):
            if payload.get("otp") == "654321":
                return httpx.Response(200, json={"success": True})
            return httpx.Response(400, json={"code": "INVALID_OTP", "message": "Invalid OTP"})
        return httpx.Response(404, json={"message": "unexpected"})

    neon = _neon_client(handler)
    transport = httpx.ASGITransport(app=main.app)
    try:
        with (
            patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
            patch_main("create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                first = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert first.status_code == 200
                old_pending = first.cookies.get("pin_recovery_session")
                assert old_pending

                # Simulate the 30s cooldown elapsing, then request a fresh OTP.
                await rate_limiter.clear_cooldown(f"pin_recovery:cooldown:{email}")
                second = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert second.status_code == 200
                new_pending = second.cookies.get("pin_recovery_session")
                assert new_pending and new_pending != old_pending

                # The previous recovery session was invalidated by the new OTP request.
                stale = await api.post(
                    "/api/auth/verify-secure-pin-otp",
                    json={"email": email, "otp": "654321"},
                    cookies={"pin_recovery_session": old_pending},
                )
                assert stale.status_code == 400
                assert "request a new verification code" in stale.json()["detail"].lower()

                # Expired pending session is rejected and cleared.
                async with db_manager.get_connection() as conn:
                    await conn.execute(
                        "UPDATE pin_reset_tokens SET expires_at = %s WHERE email = %s AND used_at IS NULL",
                        ("2000-01-01T00:00:00+00:00", email),
                    )
                    await conn.commit()
                expired = await api.post(
                    "/api/auth/verify-secure-pin-otp",
                    json={"email": email, "otp": "654321"},
                    cookies={"pin_recovery_session": new_pending},
                )
                assert expired.status_code == 400
                assert expired.json()["detail"] == "Verification code expired. Please request a new code."
                assert "pin_recovery_session" not in expired.cookies

                # Fresh OTP + repeated wrong codes hit the per-session attempt cap.
                await rate_limiter.clear_cooldown(f"pin_recovery:cooldown:{email}")
                await rate_limiter.clear_cooldown(f"reset_pin:email:{email}")
                await rate_limiter.clear_cooldown(f"reset_pin:ip:127.0.0.1")
                third = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert third.status_code == 200
                attempt_pending = third.cookies.get("pin_recovery_session")
                assert attempt_pending

                responses = []
                for _ in range(5):
                    responses.append(
                        await api.post(
                            "/api/auth/verify-secure-pin-otp",
                            json={"email": email, "otp": "111111"},
                            cookies={"pin_recovery_session": attempt_pending},
                        )
                    )
                assert [r.status_code for r in responses[:4]] == [400, 400, 400, 400]
                assert responses[4].status_code == 429
                assert "too many invalid verification attempts" in responses[4].json()["detail"].lower()
                assert "pin_recovery_session" not in responses[4].cookies
    finally:
        await _cleanup(email)
