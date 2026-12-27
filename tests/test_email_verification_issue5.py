"""Regression tests for Neon Auth registration, resend, and verification state."""

import sys
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import main
from database import db_manager
from security import hash_password

PASSWORD = "Issue5Pass#2026"
ORIGIN = "https://app.example.com"
NEON_URL = "https://neon-auth.test/neondb/auth"


class RecordingNeonClient:
    def __init__(self, handler):
        self._handler = handler
        self.calls = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False

    async def post(self, url, json=None, headers=None):
        self.calls.append((url, json or {}, headers or {}))
        return self._handler(url, json or {}, headers or {})

    async def get(self, url, params=None, headers=None, follow_redirects=None):
        self.calls.append((url, params or {}, headers or {}))
        return self._handler(url, params or {}, headers or {})


def _neon_user(email: str, uid: str | None = None, verified: bool = False) -> dict:
    return {"id": uid or str(uuid.uuid4()), "email": email, "email_verified": verified}


async def _cleanup(email: str | None = None):
    async with db_manager.get_connection() as conn:
        if email:
            await conn.execute("DELETE FROM audit_logs WHERE CAST(details AS TEXT) LIKE %s", (f"%{email}%",))
            await conn.execute("DELETE FROM user_sessions WHERE user_id IN (SELECT id FROM users WHERE email = %s)", (email,))
            await conn.execute("DELETE FROM mfa_challenges WHERE user_id IN (SELECT id FROM users WHERE email = %s)", (email,))
            await conn.execute("DELETE FROM users WHERE email = %s", (email,))
        await conn.execute(
            """DELETE FROM rate_limit_buckets
               WHERE bucket_key LIKE 'register:%' OR bucket_key LIKE 'resend_verify:%'
                  OR bucket_key LIKE 'check_verify:%' OR bucket_key LIKE 'login:%'
                  OR bucket_key LIKE 'verify_email:%'"""
        )
        await conn.commit()


async def _insert_local_user(email: str, verified: bool = False, uid: str | None = None) -> str:
    user_id = uid or str(uuid.uuid4())
    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users (id, email, password_hash, name, email_verified, role, is_active, created_at, updated_at)
               VALUES (%s, %s, %s, 'Issue5 Tester', %s, 'operator', TRUE, NOW(), NOW())""",
            (user_id, email, hash_password(PASSWORD), verified),
        )
        await conn.commit()
    return user_id


async def _register(api: httpx.AsyncClient, email: str):
    return await api.post(
        "/api/auth/register",
        json={"email": email, "password": PASSWORD, "name": "Issue5 Tester"},
    )


def _origin_patches():
    return (
        patch.object(main, "ALLOWED_ORIGINS", [ORIGIN]),
        patch.object(main, "FRONTEND_URLS", [ORIGIN]),
        patch.object(main, "FRONTEND_URL", ORIGIN),
        patch.object(main, "NEON_AUTH_URL", NEON_URL),
    )


@pytest.mark.asyncio
async def test_registration_rejects_existing_verified_neon_identity():
    await db_manager.initialize()
    email = f"pytest_issue5_dup_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=True)
    neon = RecordingNeonClient(lambda *args: (_ for _ in ()).throw(AssertionError("Neon sign-up must not be called")))
    transport = httpx.ASGITransport(app=main.app)
    try:
        patches = _origin_patches()
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await _register(api, email)

        assert response.status_code == 409
        assert "already exists" in response.json()["detail"].lower()
        assert neon.calls == []
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT id FROM users WHERE email = %s", (email,))).fetchone()
        assert row is None
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_registration_rejects_synthetic_duplicate_signup_without_creating_local_user(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_synthetic_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    fake_user_id = str(uuid.uuid4())
    existing_neon = _neon_user(email, uid=str(uuid.uuid4()), verified=True)
    neon = RecordingNeonClient(lambda url, payload, headers: httpx.Response(200, json={"user": {"id": fake_user_id, "email": email}}))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        patches = _origin_patches()
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patch("main._fetch_neon_auth_user", AsyncMock(side_effect=[None, existing_neon])),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await _register(api, email)

        assert response.status_code == 409
        assert [call[0] for call in neon.calls] == [f"{NEON_URL}/sign-up/email"]
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT id FROM users WHERE email = %s", (email,))).fetchone()
        assert row is None
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_registration_resumes_existing_unverified_neon_identity_with_otp():
    await db_manager.initialize()
    email = f"pytest_issue5_resume_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=False)
    neon = RecordingNeonClient(lambda url, payload, headers: httpx.Response(200, json={"success": True}))
    transport = httpx.ASGITransport(app=main.app)
    try:
        patches = _origin_patches()
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await _register(api, email)

        assert response.status_code == 200, response.text
        assert response.json()["user_id"] == neon_user["id"]
        assert response.json()["email_verified"] is False
        assert len(neon.calls) == 1
        url, payload, headers = neon.calls[0]
        assert url == f"{NEON_URL}/email-otp/send-verification-otp"
        assert payload == {"email": email, "type": "email-verification"}
        assert headers.get("Origin") == ORIGIN
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT id, email_verified FROM users WHERE email = %s", (email,))).fetchone()
        assert str(row[0]) == neon_user["id"]
        assert bool(row[1]) is False
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_resend_never_reports_code_sent_for_verified_orphan_or_mismatched_account(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_orphan_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=True)
    neon = RecordingNeonClient(lambda *args: (_ for _ in ()).throw(AssertionError("OTP must not be dispatched")))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        with (
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                orphan = await api.post("/api/auth/resend-email-verification", json={"email": email})

        assert orphan.status_code == 409
        orphan_data = orphan.json()
        assert orphan_data["status"] == "ACCOUNT_UNAVAILABLE"
        assert orphan_data["email_verified"] is True
        assert orphan_data["email_sent"] is False
        assert "code sent" not in orphan_data["message"].lower()
        assert neon.calls == []

        local_id = await _insert_local_user(email, verified=False)
        await _cleanup_buckets()
        with (
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                mismatch = await api.post("/api/auth/resend-email-verification", json={"email": email})

        assert mismatch.status_code == 409
        assert mismatch.json()["status"] == "ACCOUNT_CONFLICT"
        assert mismatch.json()["email_verified"] is False
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE id = %s", (local_id,))).fetchone()
        assert bool(row[0]) is False
        assert neon.calls == []
    finally:
        await _cleanup(email)


async def _cleanup_buckets():
    async with db_manager.get_connection() as conn:
        await conn.execute("DELETE FROM rate_limit_buckets")
        await conn.commit()


@pytest.mark.asyncio
async def test_resend_verified_linked_account_syncs_without_sending(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_sync_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=True)
    await _insert_local_user(email, verified=False, uid=neon_user["id"])
    neon = RecordingNeonClient(lambda *args: (_ for _ in ()).throw(AssertionError("OTP must not be dispatched")))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        with (
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await api.post("/api/auth/resend-email-verification", json={"email": email})

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ALREADY_VERIFIED"
        assert data["email_verified"] is True
        assert data["email_sent"] is False
        assert neon.calls == []
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE email = %s", (email,))).fetchone()
        assert bool(row[0]) is True
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_resend_unverified_account_dispatches_once_then_enforces_cooldown(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_send_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=False)
    await _insert_local_user(email, verified=False, uid=neon_user["id"])
    neon = RecordingNeonClient(lambda url, payload, headers: httpx.Response(200, json={"success": True}))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        with (
            patch.object(main, "NEON_AUTH_URL", NEON_URL),
            patch.object(main, "FRONTEND_URLS", [ORIGIN]),
            patch.object(main, "FRONTEND_URL", ORIGIN),
            patch.object(main, "ALLOWED_ORIGINS", [ORIGIN]),
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                first = await api.post("/api/auth/resend-email-verification", json={"email": email})
                second = await api.post("/api/auth/resend-email-verification", json={"email": email})

        assert first.status_code == 200, first.text
        data = first.json()
        assert data["status"] == "SUCCESS"
        assert data["email_sent"] is True
        assert data["email_verified"] is False
        assert data["can_resend"] is True
        assert len(neon.calls) == 1
        assert neon.calls[0][0] == f"{NEON_URL}/email-otp/send-verification-otp"
        assert neon.calls[0][1] == {"email": email, "type": "email-verification"}
        assert second.status_code == 429
        assert "wait" in second.json()["detail"].lower()
        assert len(neon.calls) == 1
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_resend_provider_failure_does_not_start_cooldown(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_fail_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=False)
    await _insert_local_user(email, verified=False, uid=neon_user["id"])
    failing = RecordingNeonClient(lambda url, payload, headers: httpx.Response(500, json={"message": "provider failed"}))
    succeeding = RecordingNeonClient(lambda url, payload, headers: httpx.Response(200, json={"success": True}))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        with (
            patch.object(main, "NEON_AUTH_URL", NEON_URL),
            patch.object(main, "FRONTEND_URLS", [ORIGIN]),
            patch.object(main, "FRONTEND_URL", ORIGIN),
            patch.object(main, "ALLOWED_ORIGINS", [ORIGIN]),
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
        ):
            with patch("main.create_resilient_async_client", lambda **kwargs: failing):
                async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                    failed = await api.post("/api/auth/resend-email-verification", json={"email": email})
            assert failed.status_code == 502
            assert "unable to send verification code" in failed.json()["detail"].lower()

            with patch("main.create_resilient_async_client", lambda **kwargs: succeeding):
                async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                    retried = await api.post("/api/auth/resend-email-verification", json={"email": email})
            assert retried.status_code == 200, retried.text
            assert retried.json()["email_sent"] is True
            assert len(succeeding.calls) == 1
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_check_verification_uses_neon_authority_and_never_marks_unverified(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_status_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=False)
    local_id = await _insert_local_user(email, verified=False, uid=neon_user["id"])
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        with patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                pending = await api.get("/api/auth/check-verification", params={"email": email})
        assert pending.status_code == 200
        assert pending.json()["status"] == "PENDING"
        assert pending.json()["email_verified"] is False
        assert pending.json()["message"] == "Email pending verification."

        verified_neon = {**neon_user, "email_verified": True}
        with patch("main._fetch_neon_auth_user", AsyncMock(return_value=verified_neon)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                verified = await api.get("/api/auth/check-verification", params={"email": email})
        assert verified.status_code == 200
        data = verified.json()
        assert data["status"] == "SUCCESS"
        assert data["email_verified"] is True
        assert data["neon_auth_verified"] is True
        assert data["message"] == "Email is verified."
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE id = %s", (local_id,))).fetchone()
        assert bool(row[0]) is True
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_verify_email_requires_neon_confirmation_before_updating_database(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_verify_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=False)
    local_id = await _insert_local_user(email, verified=False, uid=neon_user["id"])
    neon = RecordingNeonClient(lambda url, payload, headers: httpx.Response(200, json={"status": True}))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        with (
            patch.object(main, "NEON_AUTH_URL", NEON_URL),
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                unconfirmed = await api.post("/api/auth/verify-email", json={"email": email, "code": "123456"})

        assert unconfirmed.status_code == 502
        assert unconfirmed.json()["email_verified"] is False
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE id = %s", (local_id,))).fetchone()
        assert bool(row[0]) is False

        verified_neon = {**neon_user, "email_verified": True}
        with (
            patch.object(main, "NEON_AUTH_URL", NEON_URL),
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=verified_neon)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                confirmed = await api.post("/api/auth/verify-email", json={"email": email, "code": "123456"})

        assert confirmed.status_code == 200, confirmed.text
        assert confirmed.json()["success"] is True
        assert confirmed.json()["email_verified"] is True
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE id = %s", (local_id,))).fetchone()
        assert bool(row[0]) is True
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_verify_email_rejects_invalid_link_token_without_marking_verified(monkeypatch):
    await db_manager.initialize()
    email = f"pytest_issue5_token_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon_user = _neon_user(email, verified=False)
    local_id = await _insert_local_user(email, verified=False, uid=neon_user["id"])
    neon = RecordingNeonClient(lambda url, payload, headers: httpx.Response(200, json={"status": True}))
    transport = httpx.ASGITransport(app=main.app)
    monkeypatch.setattr(main.db_manager, "is_postgres", True)
    try:
        patches = _origin_patches()
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patch("main._fetch_neon_auth_user", AsyncMock(return_value=neon_user)),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await api.post(
                    "/api/auth/verify-email",
                    json={"email": email, "token": "invalid-link-token"},
                )

        assert response.status_code == 400
        data = response.json()
        assert data["email_verified"] is False
        assert "invalid or expired verification token" in data["message"].lower()
        assert len(neon.calls) == 1
        assert neon.calls[0][0] == f"{NEON_URL}/verify-email"
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE id = %s", (local_id,))).fetchone()
        assert bool(row[0]) is False
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_verify_email_reports_expired_code_without_marking_verified():
    await db_manager.initialize()
    email = f"pytest_issue5_expired_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    local_id = await _insert_local_user(email, verified=False)
    neon = RecordingNeonClient(
        lambda url, payload, headers: httpx.Response(400, json={"code": "EXPIRED_OTP", "message": "OTP expired"})
    )
    transport = httpx.ASGITransport(app=main.app)
    try:
        with (
            patch.object(main, "NEON_AUTH_URL", NEON_URL),
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await api.post("/api/auth/verify-email", json={"email": email, "code": "123456"})

        assert response.status_code == 400
        data = response.json()
        assert data["email_verified"] is False
        assert "expired" in data["message"].lower()
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE id = %s", (local_id,))).fetchone()
        assert bool(row[0]) is False
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_login_does_not_trust_unlinked_neon_verified_email():
    await db_manager.initialize()
    email = f"pytest_issue5_login_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    local_id = await _insert_local_user(email, verified=False)
    mismatched_neon = _neon_user(email, uid=str(uuid.uuid4()), verified=True)
    transport = httpx.ASGITransport(app=main.app)
    try:
        with patch("main._fetch_neon_auth_user", AsyncMock(return_value=mismatched_neon)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                blocked = await api.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert blocked.status_code == 403
        assert "not verified" in blocked.json()["detail"].lower()

        linked_neon = {**mismatched_neon, "id": local_id}
        with patch("main._fetch_neon_auth_user", AsyncMock(return_value=linked_neon)):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                allowed = await api.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert allowed.status_code == 200, allowed.text
        assert allowed.json()["status"] == "MFA_REQUIRED"
        async with db_manager.get_connection() as conn:
            row = await (await conn.execute("SELECT email_verified FROM users WHERE id = %s", (local_id,))).fetchone()
        assert bool(row[0]) is True
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_verify_email_maps_provider_errors_without_raw_diagnostics():
    await db_manager.initialize()
    email = f"pytest_issue5_err_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    await _insert_local_user(email, verified=False)
    transport = httpx.ASGITransport(app=main.app)
    try:
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
            origin_neon = RecordingNeonClient(
                lambda url, payload, headers: httpx.Response(
                    400,
                    json={
                        "code": "MISSING_ORIGIN",
                        "message": "Origin header is required when callbackURL is not an absolute URL",
                    },
                )
            )
            with (
                patch.object(main, "NEON_AUTH_URL", NEON_URL),
                patch("main.create_resilient_async_client", lambda **kwargs: origin_neon),
            ):
                origin_response = await api.post("/api/auth/verify-email", json={"email": email, "code": "123456"})

            assert origin_response.status_code == 502
            origin_data = origin_response.json()
            assert origin_data["email_verified"] is False
            assert "origin" in origin_data["message"].lower()
            assert "callbackurl" not in origin_response.text.lower()

            limited_neon = RecordingNeonClient(
                lambda url, payload, headers: httpx.Response(
                    429, json={"code": "TOO_MANY_ATTEMPTS", "message": "Too many attempts. Retry after 45 seconds."}
                )
            )
            with (
                patch.object(main, "NEON_AUTH_URL", NEON_URL),
                patch("main.create_resilient_async_client", lambda **kwargs: limited_neon),
            ):
                limited = await api.post("/api/auth/verify-email", json={"email": email, "code": "123456"})

            assert limited.status_code == 429
            assert "too many attempts" in limited.json()["message"].lower()
            assert "retry after 45" not in limited.text.lower()

            class RaisingNeonClient:
                async def __aenter__(self):
                    return self

                async def __aexit__(self, exc_type, exc, tb):
                    return False

                async def post(self, url, json=None, headers=None):
                    raise httpx.ConnectTimeout("connection to internal-neon-host.test timed out")

            with (
                patch.object(main, "NEON_AUTH_URL", NEON_URL),
                patch("main.create_resilient_async_client", lambda **kwargs: RaisingNeonClient()),
            ):
                offline = await api.post("/api/auth/verify-email", json={"email": email, "code": "123456"})

        assert offline.status_code == 502
        offline_data = offline.json()
        assert offline_data["email_verified"] is False
        assert offline_data["error_category"] == "network_connectivity"
        assert offline_data["message"] == "Unable to verify the verification code right now. Please try again later."
        assert "internal-neon-host" not in offline.text.lower()
        assert "firewall" not in offline.text.lower()
    finally:
        await _cleanup(email)


@pytest.mark.asyncio
async def test_registration_hides_raw_provider_error_detail():
    await db_manager.initialize()
    email = f"pytest_issue5_regerr_{uuid.uuid4().hex[:8]}@example.com"
    await _cleanup()
    neon = RecordingNeonClient(
        lambda url, payload, headers: httpx.Response(
            400, json={"code": "UNPROCESSABLE", "message": "internal provider detail secret-xyz"}
        )
    )
    transport = httpx.ASGITransport(app=main.app)
    try:
        patches = _origin_patches()
        with (
            patches[0],
            patches[1],
            patches[2],
            patches[3],
            patch("main.create_resilient_async_client", lambda **kwargs: neon),
        ):
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as api:
                response = await _register(api, email)

        assert response.status_code == 400
        assert response.json()["detail"] == "Registration failed. Please check your details and try again."
        assert "secret-xyz" not in response.text.lower()
    finally:
        await _cleanup(email)
