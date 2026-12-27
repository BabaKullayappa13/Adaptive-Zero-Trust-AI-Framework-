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
async def test_registration_sends_validated_callback_and_origin_to_neon_auth():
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
            patch_main("FRONTEND_URLS", ["https://app.example.com"]),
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

                # Neon Auth rejects requests without an absolute callbackURL + Origin header.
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
                assert headers["Origin"] == "https://app.example.com"
                assert valid.json()["verification_route"] == "/verify-email"

                plain = await api.post(
                    "/api/auth/register",
                    json={"email": email_plain, "password": PASSWORD, "name": "No Callback"},
                )
                assert plain.status_code == 200, plain.text
                assert len(neon_calls) == 2
                _, payload_plain, headers_plain = neon_calls[1]
                assert payload_plain["callbackURL"] == "https://app.example.com/login"
                assert headers_plain["Origin"] == "https://app.example.com"
    finally:
        await _cleanup(email_invalid)
        await _cleanup(email_valid)
        await _cleanup(email_plain)


@pytest.mark.asyncio
async def test_registration_reports_neon_origin_configuration_failure():
    await db_manager.initialize()
    email = f"pytest_cb_origin_{uuid.uuid4().hex[:8]}@example.com"
    client = RecordingNeonClient(
        lambda url, payload, headers: httpx.Response(
            403, json={"code": "INVALID_ORIGIN", "message": "Invalid origin"}
        )
    )
    transport = httpx.ASGITransport(app=main.app)
    await _cleanup()
    try:
        with (
            patch_main("ALLOWED_ORIGINS", ["https://app.example.com"]),
            patch_main("FRONTEND_URLS", ["https://app.example.com"]),
            patch_main("FRONTEND_URL", "https://app.example.com"),
            patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
            patch_main("create_resilient_async_client", lambda **kwargs: client),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                resp = await api.post(
                    "/api/auth/register",
                    json={"email": email, "password": PASSWORD, "name": "Origin Failure"},
                )
                assert resp.status_code == 502
                assert "Neon Auth allowed domains" in resp.json()["detail"]
    finally:
        await _cleanup(email)


def test_centralized_callback_utility_enforces_origin_policy(monkeypatch):
    from auth_callback import is_local_origin, primary_origin, resolve_callback_url, trusted_origins

    production_origins = trusted_origins(
        [
            "http://localhost:3000",
            "https://app.example.com",
            "https://preview-abc123.vercel.app",
        ],
        production=True,
        request_origin="http://localhost:3000",
    )
    assert production_origins == [
        "https://app.example.com",
        "https://preview-abc123.vercel.app",
    ]
    assert not is_local_origin("https://app.example.com")
    assert is_local_origin("http://localhost:3000")

    # FRONTEND_URL may be a noisy comma list with localhost first; production must pick HTTPS.
    monkeypatch.setenv("ENVIRONMENT", "production")
    origin = primary_origin(
        ["http://localhost:3000", "https://app.example.com"],
        production=True,
        frontend_origins=["http://localhost:3000", "https://app.example.com"],
    )
    assert origin == "https://app.example.com"

    callback, reason = resolve_callback_url(
        path="/login",
        configured_origins=["https://app.example.com"],
        production=True,
    )
    assert callback == "https://app.example.com/login"
    assert reason == ""

    # Leading/trailing whitespace is removed, malformed and untrusted URLs are rejected.
    trimmed, reason = resolve_callback_url(
        path="/login",
        configured_origins=["https://app.example.com"],
        production=True,
        requested="  https://app.example.com/login  ",
    )
    assert trimmed == "https://app.example.com/login"
    assert reason == ""

    for bad in (
        "https://evil.example.com/login",
        "http://app.example.com/login",
        "https://app.example.com/other",
        "https://app.example.com/log\nin",
    ):
        rejected, failure = resolve_callback_url(
            path="/login",
            configured_origins=["https://app.example.com"],
            production=True,
            requested=bad,
        )
        assert rejected is None, bad
        assert failure, bad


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
        with (
            patch_main("ALLOWED_ORIGINS", ["http://localhost:3000"]),
            patch_main("FRONTEND_URLS", ["http://localhost:3000"]),
            patch_main("FRONTEND_URL", "http://localhost:3000"),
            patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
        ):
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
            # Localhost is allowed for dev, but Neon Auth still requires the Origin header.
            assert payload == {"email": email}
            assert headers["Origin"] == "http://localhost:3000"
            assert "send-verification-otp" not in url
            assert "sign-in/email-otp" not in url
            assert "check-verification-otp" not in url
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_recovery_otp_uses_production_origin_and_redirect(monkeypatch):
    await db_manager.initialize()
    await _cleanup()
    email = f"pytest_cooldown_prod_{uuid.uuid4().hex[:8]}@example.com"
    async with db_manager.get_connection() as conn:
        await _insert_verified_user(conn, email)

    prod_origin = "https://v0-adaptive-zero-trust-ai-framework.vercel.app"
    succeeding = _neon_client(lambda url, payload, headers: httpx.Response(200, json={"success": True}))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setenv("ENVIRONMENT", "production")
    try:
        with (
            patch_main("ALLOWED_ORIGINS", ["http://localhost:3000", prod_origin]),
            patch_main("FRONTEND_URLS", ["http://localhost:3000", prod_origin]),
            patch_main("FRONTEND_URL", prod_origin),
            patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
            patch_main("create_resilient_async_client", lambda **kwargs: succeeding),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                ok = await api.post("/api/auth/forgot-secure-pin", json={"email": email})
                assert ok.status_code == 200, ok.text

        assert succeeding.calls
        url, payload, headers = succeeding.calls[0]
        assert url.endswith("/email-otp/request-password-reset")
        assert headers["Origin"] == prod_origin
        assert payload == {"email": email, "redirectTo": f"{prod_origin}/reset-secure-pin"}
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


@pytest.mark.asyncio
async def test_password_reset_forwards_origin_and_maps_provider_origin_rejection(monkeypatch):
    await db_manager.initialize()
    await _cleanup()
    email = f"pytest_pw_origin_{uuid.uuid4().hex[:8]}@example.com"
    async with db_manager.get_connection() as conn:
        await _insert_verified_user(conn, email)

    new_password = "NewResetPass#2026!"
    dev_origin = "http://localhost:3000"
    prod_origin = "https://v0-adaptive-zero-trust-ai-framework.vercel.app"
    transport = httpx.ASGITransport(app=main.app)

    async def reset(api, neon_client, headers=None):
        for key in (f"reset_pw:email:{email}", "reset_pw:ip:127.0.0.1"):
            await rate_limiter.clear_cooldown(key)
        with patch_main("create_resilient_async_client", lambda **kwargs: neon_client):
            return await api.post(
                "/api/auth/reset-password",
                json={"email": email, "otp": "654321", "new_password": new_password},
                headers=headers,
            )

    try:
        with (
            patch_main("ALLOWED_ORIGINS", [dev_origin, prod_origin]),
            patch_main("FRONTEND_URLS", [dev_origin, prod_origin]),
            patch_main("FRONTEND_URL", f"{dev_origin}, {prod_origin}"),
            patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                dev_neon = _neon_client(lambda url, payload, headers: httpx.Response(200, json={"success": True}))
                ok = await reset(api, dev_neon, headers={"Origin": dev_origin})
                assert ok.status_code == 200, ok.text

                # Neon Auth (Better Auth) rejects reset-password without a trusted Origin (MISSING_ORIGIN).
                url, payload, headers = dev_neon.calls[0]
                assert url.endswith("/email-otp/reset-password")
                assert headers["Origin"] == dev_origin
                assert payload == {"email": email, "otp": "654321", "password": new_password}

                monkeypatch.setenv("ENVIRONMENT", "production")
                prod_neon = _neon_client(lambda url, payload, headers: httpx.Response(200, json={"success": True}))
                prod_ok = await reset(api, prod_neon)
                assert prod_ok.status_code == 200, prod_ok.text
                assert prod_neon.calls[0][2]["Origin"] == prod_origin

                monkeypatch.delenv("ENVIRONMENT", raising=False)
                rejecting = _neon_client(
                    lambda url, payload, headers: httpx.Response(
                        400,
                        json={
                            "code": "MISSING_ORIGIN",
                            "message": "Origin header is required when callbackURL is not an absolute URL",
                        },
                    )
                )
                failed = await reset(api, rejecting)
                assert failed.status_code == 502
                assert "origin" in failed.json()["detail"].lower()
                assert "callbackurl" not in failed.text.lower()
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_password_reset_otp_errors_hide_raw_provider_and_connectivity_diagnostics():
    await db_manager.initialize()
    await _cleanup()
    email = f"pytest_pw_map_{uuid.uuid4().hex[:8]}@example.com"
    async with db_manager.get_connection() as conn:
        await _insert_verified_user(conn, email)

    origin = "http://localhost:3000"
    transport = httpx.ASGITransport(app=main.app)

    async def clear_buckets():
        for key in (
            f"verify_reset_otp:email:{email}",
            "verify_reset_otp:ip:127.0.0.1",
            f"forgot_pw:email:{email}",
            "forgot_pw:ip:127.0.0.1",
        ):
            await rate_limiter.clear_cooldown(key)

    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
            await clear_buckets()
            with (
                patch_main("ALLOWED_ORIGINS", [origin]),
                patch_main("FRONTEND_URLS", [origin]),
                patch_main("FRONTEND_URL", origin),
                patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
                patch_main(
                    "create_resilient_async_client",
                    lambda **kwargs: _neon_client(
                        lambda url, payload, headers: httpx.Response(
                            400,
                            json={"code": "UNKNOWN_PROVIDER_ERROR", "message": "internal provider secret-abc"},
                        )
                    ),
                ),
            ):
                verify = await api.post("/api/auth/verify-reset-otp", json={"email": email, "otp": "123456"})

            assert verify.status_code == 400
            assert verify.json()["detail"] == "Unable to verify OTP with Neon Auth."
            assert "secret-abc" not in verify.text.lower()

            await clear_buckets()
            with (
                patch_main("ALLOWED_ORIGINS", [origin]),
                patch_main("FRONTEND_URLS", [origin]),
                patch_main("FRONTEND_URL", origin),
                patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
                patch_main(
                    "create_resilient_async_client",
                    lambda **kwargs: _neon_client(
                        lambda url, payload, headers: httpx.Response(
                            400, json={"code": "COOLDOWN_ACTIVE", "message": "Please wait before retrying"}
                        )
                    ),
                ),
            ):
                cooldown = await api.post("/api/auth/forgot-password", json={"email": email})

            assert cooldown.status_code == 429
            assert "wait" in cooldown.json()["detail"].lower()

            await clear_buckets()

            class RaisingNeonClient:
                async def __aenter__(self):
                    return self

                async def __aexit__(self, exc_type, exc, tb):
                    return False

                async def post(self, url, json=None, headers=None):
                    raise httpx.ConnectError("connect to internal-neon-host.test failed")

            with (
                patch_main("ALLOWED_ORIGINS", [origin]),
                patch_main("FRONTEND_URLS", [origin]),
                patch_main("FRONTEND_URL", origin),
                patch_main("NEON_AUTH_URL", "https://neon-auth.test/neondb/auth"),
                patch_main("create_resilient_async_client", lambda **kwargs: RaisingNeonClient()),
            ):
                offline = await api.post("/api/auth/forgot-password", json={"email": email})

            assert offline.status_code == 502
            assert offline.json()["detail"] == "Authentication service is temporarily unavailable. Please try again."
            assert "internal-neon-host" not in offline.text.lower()
    finally:
        await _cleanup(email)
