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
PIN_SETUP_TOKEN_EXPIRE_MINUTES=15
PIN_ENROLLMENT_WINDOW_DAYS=180

# Risk Thresholds
RISK_ALLOW_MAX=29
RISK_CHALLENGE_MAX=59
RISK_HIGH_MAX=79

# Frontend API Routing
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
BACKEND_URL=http://127.0.0.1:8000
```

> **Note:** Separate `SMTP_*` and `RESEND_API_KEY` credentials are **no longer required** for Secure PIN Reset, because `/forgot-secure-pin` and `/reset-secure-pin` reuse existing Neon Auth Sign-In OTP flows.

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
