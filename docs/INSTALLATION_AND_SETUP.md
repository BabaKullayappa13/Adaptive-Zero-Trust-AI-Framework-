# Installation & Setup Guide

## 1. Prerequisites
- **Python:** 3.11+ (tested with virtual environment at `backend/.venv`)
- **Node.js:** 18+ with `npm`
- **Database (Optional Cloud / Default Fallback):** Neon PostgreSQL connection URL, or automatic local SQLite (`backend/zero_trust.db`)
- **Identity Provider:** Neon Auth JWKS and Auth URL (required for OTP sign-in, Forgot Password, and Secure PIN Reset)

---

## 2. Environment Variables (Placeholders Only)

Copy `.env.example` to `.env` (and `frontend/.env.local` if deploying frontend separately) and supply your own environment values — **never commit real credentials or secrets to Git**:

```env
# Database (leave blank or use local Postgres; auto-falls back to SQLite if unreachable)
DATABASE_URL=postgresql://<db_user>:<db_password>@<neon_host>/<db_name>?sslmode=require
SQLITE_DB_PATH=backend/zero_trust.db

# Neon Auth Identity Integration
NEON_AUTH_BASE_URL=https://<your-neon-auth-host>/neondb/auth
NEON_AUTH_JWKS_URL=https://<your-neon-auth-host>/neondb/auth/.well-known/jwks.json
NEXT_PUBLIC_NEON_AUTH_URL=https://<your-neon-auth-host>/neondb/auth

# Application Security & Session Policies
SECRET_KEY=<generate-high-entropy-secret-key>
ADMIN_SESSION_SECRET=<generate-admin-cookie-secret>
ADMIN_ACCESS_KEY=<generate-high-entropy-admin-access-key>
PIN_SETUP_TOKEN_EXPIRE_MINUTES=15
PIN_ENROLLMENT_WINDOW_DAYS=180

# Risk Thresholds
RISK_ALLOW_MAX=29
RISK_CHALLENGE_MAX=59
RISK_HIGH_MAX=79

# Frontend API Routing & CORS
BACKEND_API_URL=http://127.0.0.1:8000
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
FRONTEND_URL=http://localhost:3000
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

> **Note:** Separate `SMTP_*` and `RESEND_API_KEY` credentials are **no longer required** for Secure PIN Reset, because `/forgot-secure-pin` and `/reset-secure-pin` reuse existing Neon Auth Sign-In OTP flows.

> **Copy-paste warning:** Environment values in Render/Vercel must not contain trailing newlines or surrounding quotes. The backend and frontend normalize accidental control characters, but the dashboard values should still be cleaned and saved without line breaks.

---

## 2.1 Production Environment Checklist (Render backend + Vercel frontend)

### Render backend (`adaptive-zero-trust-api`)

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | Neon PostgreSQL connection string |
| `NEON_AUTH_URL` | Neon Auth base URL (for example `https://<endpoint>.neondb.auth.../neondb/auth`, no trailing slash/newline) |
| `NEON_AUTH_BASE_URL` | Fallback Neon Auth base URL (same value as `NEON_AUTH_URL`) |
| `NEON_AUTH_JWKS_URL` | `https://<neon-auth-host>/neondb/auth/.well-known/jwks.json` |
| `NEON_AUTH_ISSUER` | Expected JWT issuer (Neon Auth URL) |
| `ADMIN_ACCESS_KEY` | Required — server-side admin access key (must match the value used by the frontend admin login flow) |
| `ADMIN_SESSION_SECRET` | Signs the `admin_session` HttpOnly cookie |
| `SECRET_KEY` | Signs user JWTs (unique high-entropy value in production) |
| `FRONTEND_URL` | Frontend production origin, for example `https://<your-frontend-domain>` |
| `ALLOWED_ORIGINS` | Comma-separated frontend origins allowed by CORS (include `FRONTEND_URL`) |
| `ENVIRONMENT` | `production` |
| `SMTP_*`, `RESEND_API_KEY` | Optional; only needed for legacy email delivery |

### Vercel frontend

| Variable | Purpose |
| --- | --- |
| `BACKEND_API_URL` | Render backend origin, for example `https://adaptive-zero-trust-api.onrender.com` (set for Production and Preview) |
| `NEXT_PUBLIC_API_URL` | Same backend origin; used by client-side fallback paths |
| `NEON_AUTH_BASE_URL` / `NEON_AUTH_URL` | Neon Auth base URL for the `/api/neon-auth/*` proxy |
| `NEXT_PUBLIC_NEON_AUTH_URL` | Public Neon Auth base URL used by the browser auth client |
| `ADMIN_ACCESS_KEY` | Must match the Render `ADMIN_ACCESS_KEY` (server-only, never exposed to the browser) |
| `ADMIN_SESSION_SECRET` | Must match the Render `ADMIN_SESSION_SECRET` |
| `FRONTEND_URL` | Public frontend origin |

### Verification endpoints

- Backend: `GET /health`, `GET /api/health/db`, `GET /api/health/neon-auth`, `GET /api/health/jwks`, `GET /api/health/admin`
- Frontend proxy: `POST /api/admin/login` (JSON `{ "key": "<ADMIN_ACCESS_KEY>" }`) and `/api/neon-auth/ok`
- Expected: `/api/health/neon-auth` returns `status: healthy`, `/api/health/admin` returns `status: configured`, and admin login returns `200` with `authenticated: true`.

---

## 3. Running Locally (Windows / Linux)

### Backend Setup & Launch
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```
- Verify OpenAPI documentation at `http://127.0.0.1:8000/docs`.

### Frontend Setup & Launch
```powershell
cd frontend
npm install
npm run dev
```
- Access the user portal at `http://127.0.0.1:3000` and the Admin SOC login at `http://127.0.0.1:3000/admin/login`.

---

## 4. Re-Running ML Training & Verification Scripts
```powershell
# Run Phase I Baseline + Phase II Optuna Benchmark & Export Artifacts (writes backend/models/)
backend\.venv\Scripts\python.exe backend\ml_dataset_pipeline.py
backend\.venv\Scripts\python.exe backend\ml_model_training.py
```
