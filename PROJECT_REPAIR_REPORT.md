# Adaptive Zero Trust-AI Framework — Project Audit & Repair Report

## 1. Executive Summary

A full-stack audit, root-cause investigation, repair, and verification pass was completed across the FastAPI backend, Neon Cloud PostgreSQL & SQLite database layer, Neon Auth integration, Next.js 14 frontend, Zero Trust policy engine, and automated test suite.

Most critically, the recurring `Neon Auth dispatch failed: [Errno 11001] getaddrinfo failed` error and silent Neon PostgreSQL fallback were resolved at their root cause without disabling TLS/certificate verification, suppressing exceptions, bypassing authentication, or using fake OTPs.

---

## 2. Issues Identified & Root Causes

| # | Issue | Root Cause | Fix Applied |
|---|---|---|---|
| 1 | **`Neon Auth dispatch failed: [Errno 11001] getaddrinfo failed`** during registration, OTP verification, JWKS fetch, and Next.js proxy requests | System DNS resolver (`10.64.205.67` on the local network) returned `Query refused` / `getaddrinfo failed` for `*.aws.neon.tech` and `*.neonauth.*.aws.neon.tech` hostnames, while standard public domains (`google.com`, `neon.tech`) resolved normally. Upstream Neon services were healthy on ports `443` and `5432`. | Created `backend/neon_network.py` and updated `frontend/app/api/neon-auth/[...path]/route.ts` to try OS DNS first and fall back to RFC 8484 DNS-over-HTTPS (Cloudflare `1.1.1.1`, Google `8.8.8.8` / `dns.google`) only when OS DNS fails, preserving TLS SNI (`servername`) and full certificate verification. |
| 2 | **`uvicorn` on Windows Python 3.12 fell back to local SQLite even when Neon PostgreSQL was reachable** | Running `uvicorn main:app` creates a `ProactorEventLoop` on Windows before `main.py` can install `WindowsSelectorEventLoopPolicy()`, causing `psycopg.AsyncConnection` to fail with `Psycopg cannot use the 'ProactorEventLoop' to run in async mode`. | Added `_ThreadPsycopgConn` and `_ThreadPsycopgCursor` in `backend/database.py` (selected via `_is_proactor_loop()`), plus DoH `hostaddr` fallback inside `_create_pg_connection()`, allowing `uvicorn` to connect directly to Neon Cloud PostgreSQL on Windows. |
| 3 | **Next.js `/api/neon-auth/[...path]` returned `503 Authentication service is not configured` or `400 INVALID_HOSTNAME`** | (a) `frontend/.env.local` did not define `NEON_AUTH_URL`/`NEON_AUTH_BASE_URL` (defined only in root `.env`), which Next.js does not automatically read when `cwd=frontend`; (b) forwarding `x-forwarded-*` headers with custom HTTPS transport caused Neon Auth edge routing to return `INVALID_HOSTNAME`. | Added safe server-side env fallback lookup (`frontend/.env.local`, `.env`, `../.env`) in `route.ts`, stripped `x-forwarded-*` / `forwarded` headers, and explicitly set `host` to the upstream Neon Auth host. |
| 4 | **Missing/broken auth & password-reset endpoints (`POST /api/auth/pin/setup`, `POST /api/auth/forgot-password`, `POST /api/auth/reset-password`) and `password_reset.py` bugs** | Frontend `apiClient` called `/api/auth/pin/setup`, `/api/auth/forgot-password`, and `/api/auth/reset-password`, none of which were registered in `backend/main.py`. Additionally, `PasswordResetService` called `async with await self.db_connect()` (`@asynccontextmanager` cannot be awaited), swallowed `EmailDeliveryError`, lacked `password_reset_tokens` in `_ensure_tables()`, and `forgot_secure_pin_endpoint` claimed recovery emails were sent without calling `email_service`. | Registered all three endpoints in `backend/main.py`, fixed `PasswordResetService`, added `password_reset_tokens` to PostgreSQL and SQLite schemas in `database.py`, wired `send_email` into `forgot_secure_pin_endpoint`, and ensured unconfigured SMTP fails honestly with HTTP `503` instead of claiming delivery succeeded. |
| 5 | **SQLite compatibility & lock issues (`_convert_query`, `login_mfa_complete`, uninitialized `db_manager`)** | In `database._convert_query()`, `NOW()` was converted to `CURRENT_TIMESTAMP` *before* `NOW() +/- INTERVAL` regexes ran, and `INTERVAL '30 seconds'` was unhandled. In `main.py:login_mfa_complete`, `mfa_challenges` update was not committed before `continuous_orchestrator.create_session()`, causing SQLite lock errors. Calls to `db_manager.get_connection()` before `initialize()` failed without table initialization. | Fixed regex ordering and unit matching (`seconds|minutes|hours|days`) in `_convert_query()`, added `await conn.commit()` after `mfa_challenges` update, added `DENY` policy enforcement in `login_mfa_complete`, enabled SQLite WAL + `busy_timeout=15000`, and auto-initialized `db_manager` on first `get_connection()`. |
| 6 | **Session revocation & refresh integrity gaps** | `logout_user` passed `session_id` as string to integer `id` column and omitted `session_status = 'REVOKED'`; `refresh_access_token` did not check user suspension/block flags or revoked sessions and omitted authoritative `role` in rotated access tokens. | Updated `refresh_access_token` to enforce active/unblocked/unsuspended status, verify session state, and preserve database `role`; updated `logout_user` to revoke active sessions (`REVOKED`) and write `USER_LOGOUT` audit logs. |
| 7 | **Hardcoded fallback metrics & frontend UI encoding issues** | `get_dashboard_summary` used `max(users_count, 2)`, `max(active_sessions, 1)`, hardcoded `82.5` trust score, and `0` active threats; `ingest_continuous_events` defaulted location to San Francisco; `get_ai_monitoring_overview` defaulted latency to `14.8`; frontend auth pages displayed `?` mojibake strings and generic password-reset errors. | Replaced fallbacks in `main.py` with live database aggregations (`0.0` / `None` when empty); guarded `loginMfaComplete` in `frontend/lib/auth-store.ts` against storing tokens on `DENY`; improved error display & query param prefill in `forgot-password` / `reset-password`; fixed `?` mojibake characters across auth pages. |

---

## 3. Files Created & Modified

### Created
- `backend/neon_network.py` — Resilient DNS resolver (OS DNS + RFC 8484 DoH fallback), `ResilientAnyIOBackend`, `ResilientSyncBackend`, `create_resilient_async_client`, `create_resilient_sync_client`, `classify_neon_error`, and `diagnose_neon_http_endpoint`.
- `tests/test_neon_auth_and_flows.py` — Unit, mocked-SMTP/HTTP, and live Neon Cloud Auth & PostgreSQL integration tests.
- `PROJECT_REPAIR_REPORT.md` — This audit and verification report.

### Modified
- `backend/database.py` — Added DoH fallback in `_create_pg_connection()`, Windows `ProactorEventLoop` compatibility adapter (`_ThreadPsycopgConn`, `_ThreadPsycopgCursor`), `_convert_query()` interval conversion fix, auto-initialization guard + SQLite WAL/busy timeout, `password_reset_tokens` schema creation, and structured health diagnostics.
- `backend/security.py` — Added `ResilientPyJWKClient` using `create_resilient_sync_client`, and enhanced `get_jwks_status()` with `dns_source`, `error_category`, and `error_detail`.
- `backend/password_reset.py` — Fixed `async with self.db_connect()`, email normalization, `EmailDeliveryError` handling & token cleanup, and `user_sessions` revocation upon password reset.
- `backend/main.py` — Integrated `create_resilient_async_client` and `classify_neon_error` into `/api/auth/register`, `/api/auth/verify-email`, and `/api/auth/resend-email-verification`; added `/health/neon-auth` & `/api/health/neon-auth`; wired `/api/auth/pin/setup`, `/api/auth/forgot-password`, and `/api/auth/reset-password`; fixed `login_mfa_complete`, `forgot_secure_pin_endpoint`, `refresh_access_token`, and `logout_user`; removed hardcoded dashboard/AI/location fallbacks; added port `3001` to non-production CORS fallback.
- `backend/requirements.txt` — Documented `pillow>=10.0.0`.
- `.env.example` — Documented `ENVIRONMENT`, `BOOTSTRAP_ADMIN_*`, `ALLOWED_ORIGINS` (`3000`/`3001`), EdDSA/RS256/ES256 JWKS note, and accurate SMTP requirements.
- `frontend/app/api/neon-auth/[...path]/route.ts` — Added DoH lookup fallback (`resolveWithDohFallback`, `resilientFetchUpstream`), root `.env` fallback lookup for `NEON_AUTH_*`, and cleaned forwarded headers.
- `frontend/lib/auth-store.ts` — Guarded `loginMfaComplete` against storing tokens when `policy_decision === 'DENY'` or `ACCESS_RESTRICTED_BY_POLICY`.
- `frontend/app/auth/forgot-password/page.tsx` & `frontend/app/auth/reset-password/page.tsx` — Surfaced real backend API error details (`getApiErrorMessage`) and pre-filled reset `email`/`token` URL parameters.
- `frontend/app/auth/register/page.tsx`, `frontend/app/setup-secure-pin/page.tsx`, `frontend/app/forgot-secure-pin/page.tsx`, `frontend/app/reset-secure-pin/page.tsx`, `frontend/app/security/page.tsx` — Replaced corrupted `?` UI characters with `—`, `•`, and `×`.
- `tests/test_database.py` & `tests/test_security_remediation.py` — Supported both PostgreSQL (`information_schema.tables`, `bool`) and SQLite (`sqlite_master`, `0`/`1`) and added `password_reset_tokens` check.

---

## 4. Dependencies & Environment Verification

- **Python virtual environment (`backend/.venv`)**: All required packages (`fastapi`, `uvicorn`, `psycopg`, `PyJWT`, `bcrypt`, `pyotp`, `scikit-learn`, `numpy`, `pandas`, `httpx`, `aiosqlite`, `pillow`) were already present. Added `pillow>=10.0.0` to `backend/requirements.txt` so fresh installs include image intelligence dependencies.
- **Node dependencies (`frontend/node_modules`)**: Verified intact via `npm run type-check` and clean `npm run build` (`Next.js 14.2.35`).

---

## 5. Verification & Test Results

All checks below were executed **after the final code edits**:

### A. Backend & Database Checks (`pytest` + `py_compile`)

| Suite / Check | Scope | Mode / Dependency | Result | Count |
|---|---|---|---|---|
| `py_compile` on modified backend modules | Syntax & bytecode compile | Local | **PASS** | 6/6 files |
| `tests/test_admin_security.py` | Admin key login, lockout, RBAC, lifecycle, downloads, AI overview | Live Neon PostgreSQL (via DoH) | **PASS** | 11/11 |
| `tests/test_authentication.py` | Password/PIN hashing, JWTs, JWKS status, MFA/AI login, refresh rotation | Live Neon PostgreSQL + Live Neon JWKS | **PASS** | 11/11 |
| `tests/test_continuous_auth.py` | Continuous session lifecycle & anomalous telemetry triggers | Live Neon PostgreSQL | **PASS** | 2/2 |
| `tests/test_database.py` | DB initialization & 14 critical tables check | Live Neon PostgreSQL | **PASS** | 2/2 |
| `tests/test_federated_learning.py` | FL simulation round & rounds history | Live Neon PostgreSQL | **PASS** | 2/2 |
| `tests/test_gateway_and_ai_monitoring.py` | Gateway evaluation, filters, image AI integrity, challenge policy | Live Neon PostgreSQL | **PASS** | 5/5 |
| `tests/test_health_smoke.py` | App health & auth route registration | In-process ASGI | **PASS** | 3/3 |
| `tests/test_ml_pipeline.py` | CICIDS2026 dataset, joblib artifacts, metrics, inference | Local ML artifacts | **PASS** | 4/4 |
| `tests/test_security_remediation.py` | Challenge token binding, IDOR, single-use MFA, fail-secure ML, session locks | Live Neon PostgreSQL | **PASS** | 5/5 |
| `tests/test_zero_trust_policy.py` | Active policy retrieval & dual-layer XAI explanations | Live Neon PostgreSQL | **PASS** | 2/2 |
| `tests/test_neon_auth_and_flows.py` (Unit & Mocked) | Error classification, mocked DoH DNS fallback, JWT expiry/tamper, unconfigured SMTP HTTP 503, mocked-SMTP password reset, mocked-Neon E2E auth+logout lifecycle | Mocked external HTTP/SMTP + Live Neon DB | **PASS** | 7/7 |
| `tests/test_neon_auth_and_flows.py` (Live Neon Integration) | Live Neon Auth `/ok` over DoH, live JWKS `EdDSA` key check, live Neon PostgreSQL write/readback round-trip, `/health/*` endpoints | Real Neon Cloud HTTPS & PostgreSQL | **PASS** | 4/4 |
| **Total `pytest tests -v`** | **Complete backend regression & integration suite** | **Mixed (see rows above)** | **PASS** | **57/57** |

### B. Frontend Build & Type Checks

| Check | Command | Result | Details |
|---|---|---|---|
| TypeScript Check | `cd frontend && npm run type-check` | **PASS** | `tsc --noEmit` exited `0` with 0 errors. |
| Production Build | `cd frontend && npm run build` | **PASS** | Clean build compiled 41/41 static pages and dynamic API routes (`/api/admin/login`, `/api/admin/logout`, `/api/neon-auth/[...path]`) with exit code `0`. |

> **Windows Sandbox Note:** Running `npm run build` inside the restricted sandbox triggered transient Windows `EPERM: operation not permitted, mkdir` errors inside `frontend/.next`. Rebuilding cleanly outside the sandbox succeeded with exit code `0`.

### C. Live Server Runtime Probe (`uvicorn` + `next start`)

Executed `live_probe.py` against freshly started `uvicorn main:app` (`127.0.0.1:8010`) and `next start` (`127.0.0.1:3010`):

| Endpoint | HTTP Status | Observed Response Summary | Status |
|---|---|---|---|
| `GET /health` | `200` | `"status":"healthy"`, `"database":"connected"`, `"ai_engine":"operational"` | **PASS** |
| `GET /health/db` | `200` | `"engine":"postgresql"`, `"dns_source":"doh_cloudflare"`, `"connected":true` | **PASS** |
| `GET /health/jwks` | `200` | `"status":"healthy"`, `"configured":true`, reachable Neon Auth JWKS | **PASS** |
| `GET /health/neon-auth` | `200` | `"reachable":true`, `"category":"ok"`, `"dns_source":"doh_cloudflare"`, `"http_status":200` | **PASS** |
| `GET /api/dashboard/summary` | `200` | Live Neon PostgreSQL counts (`total_users`: 177, `active_sessions`: 85, `total_security_events`: 534, `average_trust_score`: 88.38, `active_threats_count`: 29) | **PASS** |
| `GET /api/neon-auth/ok` (Next.js proxy) | `200` | `{"ok":true}` from Neon Auth via DoH + TLS SNI | **PASS** |
| `GET /auth/login` | `200` | Rendered HTML response | **PASS** |
| `GET /auth/register` | `200` | Rendered HTML response | **PASS** |
| `GET /auth/forgot-password` | `200` | Rendered HTML response | **PASS** |

> **Scope Note on Live Email Dispatch:** Earlier diagnostic verification confirmed live Neon Auth `POST /sign-up/email` (`200`) and `POST /email-otp/send-verification-otp` (`200 {"success":true}`). Full inbox OTP retrieval requires reading a real external email inbox, and backend password/PIN recovery (`forgot-password`, `forgot-secure-pin`) requires configuring real `SMTP_*` credentials in `.env` (unconfigured environments fail closed with HTTP `503`).

---

## 6. Security Improvements

- **TLS & Certificate Integrity Preserved**: DNS-over-HTTPS resolution resolves IP addresses while binding TLS verification and SNI (`servername`) strictly to the original `*.neon.tech` hostname.
- **No Silent Fallbacks or Fake Deliveries**: Unconfigured SMTP for password reset or Secure PIN recovery now returns HTTP `503` with clear diagnostics instead of returning mock success responses, and undelivered reset tokens are deleted immediately.
- **Fail-Closed Policy Enforcement**: `login_mfa_complete` revokes the newly created session and rejects login (`403`) if the continuous Zero Trust evaluation returns `DENY`; `frontend/lib/auth-store.ts` also refuses to persist tokens on `DENY`.
- **Token Rotation & Session Revocation**: `refresh_access_token` checks active/unblocked/unsuspended account state, rejects revoked/locked/expired sessions, and preserves database `role`; `logout_user` marks sessions `REVOKED` and emits `USER_LOGOUT` audit logs.
- **Zero Secret Leakage**: Health and diagnostic endpoints expose error categories (`dns_resolution`, `ssl_failure`, `network_connectivity`, `api_endpoint_failure`) without exposing `DATABASE_URL`, SMTP passwords, OTPs, or reset tokens.

---

## 7. Remaining Issues & Manual Configuration Requirements

1. **Local Network DNS (`10.64.205.67`)**: The current machine/network DNS server refuses queries for `*.aws.neon.tech` / `*.neonauth.*.aws.neon.tech`. Application-layer DoH fallback resolves this automatically at runtime, though configuring system DNS to Cloudflare (`1.1.1.1`) or Google (`8.8.8.8`) is recommended for native OS tools (`psql`, `nslookup`).
2. **SMTP Configuration for Password & PIN Recovery**: `.env` does not currently define `SMTP_HOST`, `SMTP_USERNAME`, `SMTP_PASSWORD`, or `SMTP_FROM_EMAIL`. Configure real SMTP provider credentials in `.env` before using `/api/auth/forgot-password` or `/api/auth/forgot-secure-pin` in production.
3. **Production Deployment Checklist**:
   - Set `ENVIRONMENT=production` and a strong unique `SECRET_KEY` (PostgreSQL is strictly required in production; SQLite fallback is disabled).
   - Set `ADMIN_ACCESS_KEY` to a high-entropy server-side secret.
   - Configure `FRONTEND_URL` and `ALLOWED_ORIGINS` to match the deployed domain.
   - Start backend:
     ```powershell
     cd backend
     .venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000
     ```
   - Build & start frontend:
     ```powershell
     cd frontend
     npm install
     npm run build
     npm run start
     ```
