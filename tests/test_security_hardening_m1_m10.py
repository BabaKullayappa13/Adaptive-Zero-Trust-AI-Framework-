"""
Comprehensive Security Hardening & AI/ML Integrity Verification Suite (M1–M10, Phase 6 & Phase 7)
"""

import io
import json
import os
import sys
import uuid
import tempfile
from pathlib import Path
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import jwt
import pytest
from PIL import Image
from cryptography.hazmat.primitives.asymmetric import rsa
from dotenv import load_dotenv
from fastapi import HTTPException
from fastapi.testclient import TestClient

backend_dir = str(Path(__file__).resolve().parent.parent / "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

env_path = Path(backend_dir) / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)

from main import app
from database import db_manager
from rate_limiter import rate_limiter, enforce_rate_limit
from security import (
    hash_password,
    verify_password,
    validate_password_strength,
    create_access_token,
    create_challenge_token,
    verify_neon_jwks_token,
    revoke_token_jti,
    is_token_jti_revoked,
)
from research_evaluation import ResearchEvaluationModule
from ieee_baseline_comparison import IEEEBaselineComparison
from federated_learning import FederatedLearningService
from image_classifier import ImageClassifierService


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


# ==============================================================================
# M1: Public / Monitoring / Research Endpoint Authentication & Scoping
# ==============================================================================

def test_m1_unauthenticated_access_rejected(client: TestClient):
    """Previously public telemetry, research, and federated endpoints must require authentication."""
    get_endpoints = [
        "/api/dashboard/summary",
        "/api/zero-trust/control-panel",
        "/api/cloud/gateway/telemetry",
        "/api/policies/audit/stats",
        "/api/federated/rounds/history",
        "/api/federated/models",
        "/api/research/metrics/latest",
        "/api/research/dashboard/summary",
        "/api/research/threats/summary",
        "/api/research/baseline-comparison/report",
        "/api/research/compliance-score",
        "/api/research/behavioral-accuracy",
    ]
    for path in get_endpoints:
        resp = client.get(path)
        assert resp.status_code == 401, f"Expected 401 on GET {path}, got {resp.status_code}: {resp.text}"

    resp_xai = client.post("/api/explainability/feature-importance", json={"session_id": "test"})
    assert resp_xai.status_code == 401, f"Expected 401 on POST /api/explainability/feature-importance, got {resp_xai.status_code}"


@pytest.mark.asyncio
async def test_m1_dashboard_summary_user_scoping(client: TestClient):
    """Ordinary authenticated users only see their own scoped summary, not other users' records."""
    await db_manager.initialize()
    uid_a = str(uuid.uuid4())
    uid_b = str(uuid.uuid4())
    sess_tok_a = f"tok-{uuid.uuid4()}"
    email_a = f"m1-a-{uid_a[:8]}@example.com"
    email_b = f"m1-b-{uid_b[:8]}@example.com"
    now = datetime.now(timezone.utc)
    expires = now + timedelta(hours=1)
    audit_b_id = str(uuid.uuid4())

    async with db_manager.get_connection() as conn:
        for uid, em in ((uid_a, email_a), (uid_b, email_b)):
            await conn.execute(
                """INSERT INTO users (id, email, password_hash, name, role, is_active, email_verified)
                   VALUES (%s, %s, %s, 'M1 Scope User', 'user', TRUE, TRUE)""",
                (uid, em, hash_password("StrongPass123!"))
            )
        await conn.execute(
            """INSERT INTO user_sessions
               (user_id, session_token, session_status, is_active, trust_score, expires_at, created_at, last_activity)
               VALUES (%s, %s, 'ACTIVE', TRUE, 88.0, %s, %s, %s)""",
            (uid_a, sess_tok_a, expires, now, now)
        )
        s_res = await conn.execute(
            "SELECT id FROM user_sessions WHERE session_token = %s",
            (sess_tok_a,),
        )
        s_row = await s_res.fetchone()
        sid_a = str(s_row[0])

        await conn.execute(
            """INSERT INTO audit_logs
               (id, user_id, action_type, status, risk_level, trust_level, details, created_at)
               VALUES (%s, %s, 'PRIVATE_USER_B_ACTION', 'SUCCESS', 'LOW', 'NORMAL', %s, %s)""",
            (audit_b_id, uid_b, json.dumps({"note": "secret-b-detail"}), now)
        )
        await conn.commit()

    try:
        token_a = create_access_token(user_id=uid_a, email=email_a, role="user", session_id=sid_a)
        resp = client.get("/api/dashboard/summary", headers={"Authorization": f"Bearer {token_a}"})
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data.get("total_users") == 1
        assert data.get("total_security_events") == 0
        assert "secret-b-detail" not in str(data)
        assert "PRIVATE_USER_B_ACTION" not in str(data)
    finally:
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM audit_logs WHERE id = %s OR user_id IN (%s, %s)", (audit_b_id, uid_a, uid_b))
            await conn.execute("DELETE FROM user_sessions WHERE user_id IN (%s, %s)", (uid_a, uid_b))
            await conn.execute("DELETE FROM users WHERE id IN (%s, %s)", (uid_a, uid_b))
            await conn.commit()


# ==============================================================================
# M2: Secure PIN Setup Requires Verified Email + Valid Challenge + Atomic Once
# ==============================================================================

@pytest.mark.asyncio
async def test_m2_pin_setup_requires_challenge_and_is_single_use(client: TestClient):
    """PIN setup must reject unverified users, missing/invalid challenges, and duplicate overwrites."""
    await db_manager.initialize()
    uid = str(uuid.uuid4())
    email = f"m2-pin-{uid[:8]}@example.com"
    cid = str(uuid.uuid4())
    now = datetime.now(timezone.utc)

    async with db_manager.get_connection() as conn:
        await conn.execute(
            """INSERT INTO users (id, email, password_hash, name, role, is_active, email_verified, secure_pin_configured)
               VALUES (%s, %s, %s, 'M2 Pin User', 'user', TRUE, FALSE, FALSE)""",
            (uid, email, hash_password("StrongPass123!"))
        )
        await conn.execute(
            """INSERT INTO mfa_challenges
               (id, user_id, challenge_type, status, expires_at, created_at)
               VALUES (%s, %s, 'PIN_SETUP', 'PENDING', %s, %s)""",
            (cid, uid, now + timedelta(minutes=10), now)
        )
        await conn.commit()

    try:
        signed_challenge = create_challenge_token(
            user_id=uid,
            email=email,
            challenge_id=cid,
            challenge_type="PIN_SETUP",
        )

        # 1. Without challenge token or Bearer -> 401
        r_no_auth = client.post(
            "/api/auth/setup-secure-pin",
            json={"email": email, "secret_pin": "492715", "confirm_pin": "492715"},
        )
        assert r_no_auth.status_code in (401, 403), r_no_auth.text

        # 2. Unverified email even with challenge -> 403
        r_unverified = client.post(
            "/api/auth/setup-secure-pin",
            json={"email": email, "secret_pin": "492715", "confirm_pin": "492715", "challenge_token": signed_challenge},
        )
        assert r_unverified.status_code == 403, r_unverified.text

        # Verify email in DB
        async with db_manager.get_connection() as conn:
            await conn.execute("UPDATE users SET email_verified = TRUE WHERE id = %s", (uid,))
            await conn.commit()

        # 3. Valid verified email + signed challenge_token -> 200
        r_ok = client.post(
            "/api/auth/setup-secure-pin",
            json={"email": email, "secret_pin": "492715", "confirm_pin": "492715", "challenge_token": signed_challenge},
        )
        assert r_ok.status_code == 200, r_ok.text
        assert str(r_ok.json().get("status", "")).lower() == "success"

        # 4. Reusing same challenge or trying to overwrite configured PIN -> rejected (400/401/409)
        r_replay = client.post(
            "/api/auth/setup-secure-pin",
            json={"email": email, "secret_pin": "836194", "confirm_pin": "836194", "challenge_token": signed_challenge},
        )
        assert r_replay.status_code in (400, 401, 409), r_replay.text
    finally:
        await rate_limiter.clear_failed_attempts(f"setup_pin:{email}")
        async with db_manager.get_connection() as conn:
            await conn.execute("DELETE FROM rate_limit_buckets WHERE bucket_key LIKE %s", (f"pin_setup:%",))
            await conn.execute("DELETE FROM audit_logs WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM mfa_challenges WHERE user_id = %s", (uid,))
            await conn.execute("DELETE FROM users WHERE id = %s", (uid,))
            await conn.commit()


# ==============================================================================
# M3: Session Binding, Cross-User Ownership, Revocation & Inactivity Auto-Lock
# ==============================================================================

@pytest.mark.asyncio
async def test_m3_session_binding_revocation_and_inactivity_lock(client: TestClient):
    """Local JWTs must require valid owned session, respect JTI revocation, and lock on inactivity."""
    await db_manager.initialize()
    uid_a = str(uuid.uuid4())
    uid_b = str(uuid.uuid4())
    sess_tok_b = f"tok-{uuid.uuid4()}"
    email_a = f"m3-a-{uid_a[:8]}@example.com"
    email_b = f"m3-b-{uid_b[:8]}@example.com"
    now = datetime.now(timezone.utc)
    revoked_jti = None

    async with db_manager.get_connection() as conn:
        for uid, em in ((uid_a, email_a), (uid_b, email_b)):
            await conn.execute(
                """INSERT INTO users (id, email, password_hash, name, role, is_active, email_verified)
                   VALUES (%s, %s, %s, 'M3 Session User', 'user', TRUE, TRUE)""",
                (uid, em, hash_password("StrongPass123!"))
            )
        await conn.execute(
            """INSERT INTO user_sessions
               (user_id, session_token, session_status, is_active, trust_score, expires_at, created_at, last_activity, inactivity_threshold_seconds)
               VALUES (%s, %s, 'ACTIVE', TRUE, 90.0, %s, %s, %s, 600)""",
            (uid_b, sess_tok_b, now + timedelta(hours=1), now, now)
        )
        s_res = await conn.execute("SELECT id FROM user_sessions WHERE session_token = %s", (sess_tok_b,))
        sid_b = str((await s_res.fetchone())[0])
        await conn.commit()

    try:
        # 1. Local access token missing session_id -> rejected (401)
        tok_no_sid = create_access_token(user_id=uid_a, email=email_a, role="user", session_id=None)
        r_no_sid = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_no_sid}"})
        assert r_no_sid.status_code == 401, r_no_sid.text

        # 2. User A forging User B's session_id -> rejected (401) because ownership check fails
        tok_stolen_sid = create_access_token(user_id=uid_a, email=email_a, role="user", session_id=sid_b)
        r_stolen = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_stolen_sid}"})
        assert r_stolen.status_code == 401, r_stolen.text

        # 3. Valid User B token works, then stale last_activity triggers HTTP 423 (LOCKED)
        tok_b = create_access_token(user_id=uid_b, email=email_b, role="user", session_id=sid_b)
        r_ok = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_b}"})
        assert r_ok.status_code == 200, r_ok.text

        async with db_manager.get_connection() as conn:
            stale_ts = now - timedelta(hours=2)
            await conn.execute(
                "UPDATE user_sessions SET last_activity = %s WHERE id = %s",
                (stale_ts, int(sid_b)),
            )
            await conn.commit()

        r_locked = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_b}"})
        assert r_locked.status_code == 423, r_locked.text

        # 4. Revoked JTI is permanently denied even if session becomes active again
        async with db_manager.get_connection() as conn:
            await conn.execute(
                "UPDATE user_sessions SET session_status = 'ACTIVE', is_active = TRUE, last_activity = %s WHERE id = %s",
                (datetime.now(timezone.utc), int(sid_b)),
            )
            await conn.commit()

        decoded = jwt.decode(tok_b, options={"verify_signature": False})
        revoked_jti = decoded["jti"]
        await revoke_token_jti(revoked_jti, expires_at=now + timedelta(hours=1))
        assert await is_token_jti_revoked(revoked_jti) is True
        r_revoked = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok_b}"})
        assert r_revoked.status_code == 401, r_revoked.text
    finally:
        async with db_manager.get_connection() as conn:
            if revoked_jti:
                await conn.execute("DELETE FROM revoked_tokens WHERE jti = %s", (revoked_jti,))
            await conn.execute("DELETE FROM user_sessions WHERE user_id IN (%s, %s)", (uid_a, uid_b))
            await conn.execute("DELETE FROM users WHERE id IN (%s, %s)", (uid_a, uid_b))
            await conn.commit()


# ==============================================================================
# M4 & M5: Persistent DB-Backed Rate Limiting & Admin Lockout
# ==============================================================================

@pytest.mark.asyncio
async def test_m4_m5_persistent_rate_limiter_and_admin_lockout(client: TestClient):
    """Rate limiter buckets and admin lockouts persist across memory resets via DB/Redis."""
    await db_manager.initialize()
    test_key = f"test_rl_{uuid.uuid4().hex[:10]}"
    lock_key = f"test_lock_{uuid.uuid4().hex[:10]}"

    try:
        # 1. Fixed-window check_and_increment persists in DB across local cache wipe
        allowed1, _ = await rate_limiter.check_and_increment(test_key, max_requests=2, window_seconds=60)
        assert allowed1 is True
        rate_limiter.requests.clear()
        allowed2, _ = await rate_limiter.check_and_increment(test_key, max_requests=2, window_seconds=60)
        assert allowed2 is True
        with pytest.raises(HTTPException) as exc:
            await enforce_rate_limit(test_key, max_requests=2, window_seconds=60)
        assert exc.value.status_code == 429

        # 2. Failed-attempt lockout persists across local cache wipe
        await rate_limiter.record_failed_attempt(lock_key, max_attempts=2, lockout_seconds=120)
        assert await rate_limiter.get_lockout_remaining(lock_key) == 0
        await rate_limiter.record_failed_attempt(lock_key, max_attempts=2, lockout_seconds=120)
        rate_limiter.lockouts.clear()
        remaining = await rate_limiter.get_lockout_remaining(lock_key)
        assert remaining > 0
        await rate_limiter.clear_failed_attempts(lock_key)
        assert await rate_limiter.get_lockout_remaining(lock_key) == 0
    finally:
        await rate_limiter.clear_failed_attempts(test_key)
        await rate_limiter.clear_failed_attempts(lock_key)
        async with db_manager.get_connection() as conn:
            await conn.execute(
                "DELETE FROM rate_limit_buckets WHERE bucket_key IN (%s, %s)",
                (test_key, f"lockout:{lock_key}"),
            )
            await conn.commit()


# ==============================================================================
# M8: Neon JWKS Issuer, Audience, Algorithm & Rotation Validation
# ==============================================================================

def test_m8_neon_jwks_rejects_bad_alg_and_issuer_and_handles_rotation():
    """Neon JWKS verification must reject alg=none/HS256, wrong iss/aud, and retry once on key rotation."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = private_key.public_key()
    expected_issuer = "https://auth.example.neon.tech/neondb/auth"
    expected_aud = "azt-client"

    class _MockSigningKey:
        def __init__(self, key):
            self.key = key

    now = datetime.now(timezone.utc)
    valid_token = jwt.encode(
        {
            "sub": "neon-user-123",
            "email": "neon@example.com",
            "iss": expected_issuer,
            "aud": expected_aud,
            "exp": int((now + timedelta(minutes=10)).timestamp()),
            "iat": int(now.timestamp()),
        },
        private_key,
        algorithm="RS256",
        headers={"kid": "kid-1"},
    )

    class _MockJWKClient:
        def __init__(self):
            self.calls = 0

        def get_signing_key_from_jwt(self, token):
            self.calls += 1
            if self.calls == 1:
                raise jwt.exceptions.PyJWKClientError("Unknown kid (rotation)")
            return _MockSigningKey(public_key)

    mock_client = _MockJWKClient()
    with patch("security.NEON_AUTH_URL", expected_issuer), \
         patch("security.NEON_AUTH_ISSUER", expected_issuer), \
         patch("security.NEON_AUTH_AUDIENCE", expected_aud), \
         patch("security.NEON_AUTH_JWKS_URL", f"{expected_issuer}/.well-known/jwks.json"), \
         patch("security._jwks_clients", {f"{expected_issuer}/.well-known/jwks.json": mock_client}), \
         patch("security.get_jwks_client", return_value=mock_client):
        # 1. Key rotation recovery: 1st call raises PyJWKClientError, retry succeeds
        decoded = verify_neon_jwks_token(valid_token)
        assert decoded["sub"] == "neon-user-123"
        assert mock_client.calls == 2

        # 2. Unsigned alg=none token must be rejected with 401
        none_token = jwt.encode(
            {"sub": "x", "iss": expected_issuer, "aud": expected_aud, "exp": int((now + timedelta(minutes=5)).timestamp())},
            "",
            algorithm="none",
        )
        with pytest.raises(HTTPException) as exc_none:
            verify_neon_jwks_token(none_token)
        assert exc_none.value.status_code == 401

        # 3. Wrong issuer must be rejected with 401
        bad_iss_token = jwt.encode(
            {
                "sub": "x",
                "iss": "https://evil.example.com",
                "aud": expected_aud,
                "exp": int((now + timedelta(minutes=5)).timestamp()),
            },
            private_key,
            algorithm="RS256",
        )
        with pytest.raises(HTTPException) as exc_iss:
            verify_neon_jwks_token(bad_iss_token)
        assert exc_iss.value.status_code == 401


# ==============================================================================
# M9: Password Hashing (>72 Bytes) & Complexity Validation
# ==============================================================================

def test_m9_long_password_hashing_and_strength_policy():
    """Passwords >72 bytes must NOT collide due to bcrypt 72-byte truncation."""
    prefix = "A" * 72 + "Strong!9"
    p1 = prefix + "_suffix_one"
    p2 = prefix + "_suffix_two"

    h1 = hash_password(p1)
    assert h1.startswith("bcrypt-sha256$")
    assert verify_password(p1, h1) is True
    assert verify_password(p2, h1) is False

    # Short <=72-byte password stays standard bcrypt and verifies cleanly
    short_pw = "ValidPass123!"
    h_short = hash_password(short_pw)
    assert h_short.startswith("$2")
    assert verify_password(short_pw, h_short) is True

    # Complexity checks
    ok_weak, _ = validate_password_strength("weak")
    assert ok_weak is False
    ok_strong, _ = validate_password_strength("ValidPass123!")
    assert ok_strong is True


# ==============================================================================
# M10: File Upload Path Traversal & CSRF Origin Guard
# ==============================================================================

def test_m10_upload_filename_sanitization():
    """ImageClassifierService must neutralize path traversal characters in uploaded filenames."""
    buf = io.BytesIO()
    Image.new("RGB", (16, 16), color=(10, 20, 30)).save(buf, format="PNG")
    png_bytes = buf.getvalue()

    svc = ImageClassifierService(db_manager.get_connection)
    result = svc.validate_and_extract_features(png_bytes, "../../../../etc/passwd.png")
    assert ".." not in result["filename"]
    assert "/" not in result["filename"]
    assert "\\" not in result["filename"]
    assert result["filename"] == "passwd.png"


def test_m10_csrf_rejects_cross_origin_cookie_mutation(client: TestClient):
    """Cookie-authenticated state-changing requests with a foreign Origin must receive HTTP 403."""
    client.cookies.set("admin_jwt", "dummy-cookie-token")
    try:
        resp = client.post(
            "/api/admin/logout",
            headers={"Origin": "https://attacker.example.com"},
        )
        assert resp.status_code == 403, resp.text
    finally:
        client.cookies.clear()


# ==============================================================================
# Phase 6 & Phase 7: Honest Evaluation Reporting (No Fabricated Metrics)
# ==============================================================================

@pytest.mark.asyncio
async def test_phase6_research_evaluation_no_fabricated_metrics():
    """When evaluation_results.json is absent, Research & Baseline modules must report insufficient data."""
    await db_manager.initialize()
    with tempfile.TemporaryDirectory() as empty_dir:
        re_mod = ResearchEvaluationModule(db_manager.get_connection, models_dir=empty_dir)
        latest = await re_mod.get_latest_metrics()
        assert latest["status"] == "Insufficient evaluation data"
        assert latest["evaluated"] is False
        for metric_key in (
            "authentication_accuracy",
            "unauthorized_detection_rate",
            "precision",
            "recall",
            "f1_score",
            "roc_auc",
            "average_decision_latency_ms",
        ):
            assert latest["metrics"][metric_key] is None

        cmp_mod = IEEEBaselineComparison(db_manager.get_connection, models_dir=empty_dir)
        report = await cmp_mod.get_comparison_report()
        assert report["status"] == "Insufficient evaluation data"
        assert report["evaluated"] is False
        assert report["best_model_used"] is None
        assert report["metrics_comparison"] == []


@pytest.mark.asyncio
async def test_phase7_federated_learning_requires_real_partitions():
    """Federated simulation must not emit fabricated 0.975 metrics when dataset partitions are absent."""
    await db_manager.initialize()
    with tempfile.TemporaryDirectory() as empty_root:
        fl_svc = FederatedLearningService(
            db_manager.get_connection,
            data_root=empty_root,
            models_dir=empty_root,
        )
        res = await fl_svc.run_simulation_round()
        assert res["status"] == "insufficient_training_data"
        assert res["framework_mode"] == "local_simulation_prototype"
        assert res["independent_cloud_deployment"] is False
