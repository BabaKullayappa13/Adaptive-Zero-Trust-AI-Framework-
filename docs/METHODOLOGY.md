# End-to-End Methodology & Operational Workflows

This document traces the five core operational pipelines from browser event or API request down to PostgreSQL/SQLite persistence.

---

## 1. User Provisioning, Onboarding & Blank-by-Default PIN Workflow

![User Registration & Secure PIN Lifecycle](diagrams/diag_6_user_auth_secure_pin.png)

1. **Account Creation (`POST /api/auth/register`):**
   - Validates password strength across 5 rules (minimum 8 chars, uppercase, lowercase, digit, special symbol) in both React form state and FastAPI Pydantic schema.
   - Hashes password with `bcrypt` (`rounds=12`) — zero plaintext storage or log emission.
   - Issues verification token / Neon Auth verification check; unverified accounts are rejected at login (`HTTP 403`).
2. **Initial Two-Stage Login (`POST /api/auth/login` -> `POST /api/auth/login-mfa-complete`):**
   - Stage 1 validates email/password and verified email status.
   - If the user has not yet configured a 6-digit Secure PIN (`has_secure_pin=False`), the backend issues a short-lived `PIN_SETUP` token (`15 minutes`, renewable within a `180-day` enrollment eligibility window) and redirects the user to `/setup-secure-pin`.
   - **`/setup-secure-pin` Enforcement:** Input fields load **completely blank** (zero hardcoded default PIN). The user manually enters and confirms their own 6-digit numeric PIN (`^\d{6}$`), which is hashed with `bcrypt` before Stage 2 login completes.
3. **Self-Service Secure PIN Reset (Neon Auth Sign-In OTP):**
   - Requesting a PIN reset at `/forgot-secure-pin` triggers Neon Auth `/sign-in/email-otp` (zero external SMTP/Resend dependency).
   - Submitting the 6-digit OTP to `POST /api/auth/verify-secure-pin-otp` verifies identity via Neon Auth, writes a single-use `pin_reset_tokens` row, and sets an `HttpOnly` `pin_reset_session` cookie.
   - `/reset-secure-pin` (`POST /api/auth/reset-secure-pin`) atomically updates `users.pin_hash`, consumes the reset token, and revokes existing active JWT sessions (`user_sessions` + `revoked_tokens`).

---

## 2. Two-Stage Adaptive Zero Trust Login Gate

![Two-Stage Zero Trust Auth Workflow](diagrams/diag_2_zt_auth_workflow.png)

1. First-factor credential verification evaluates device fingerprint trust (`device_fingerprint.py`), IP/geolocation delta (`location_tracking.py`), and historical failures (`login_history`).
2. On credential match, FastAPI inserts a single-use `MFA_VERIFY` row in `mfa_challenges` with a **5-minute expiration** and **5-attempt maximum**.
3. `POST /api/auth/login-mfa-complete` atomically executes `UPDATE mfa_challenges SET consumed_at = NOW() WHERE id = ... AND consumed_at IS NULL`, blocking concurrent replay attacks even under race conditions.
4. On valid 6-digit PIN verification, FastAPI mints an active session record in `user_sessions` (`session_status = 'ACTIVE'`) bound to the JWT `jti` and persists an initial Trust/Risk evaluation.

---

## 3. Continuous Behavioral Authentication & HTTP 423 Enforcement

![Continuous Behavioral & HTTP 423 Workflow](diagrams/diag_3_continuous_behavioral_workflow.png)

1. `behaviorTracker.ts` samples DOM interaction metrics every cycle (keystroke speed, interval variance, mouse velocity, pointer travel distance, click rate, scroll rate, idle seconds) and transmits deltas via `POST /api/continuous/events` and `POST /api/session/heartbeat`.
2. `ContinuousAuthenticationOrchestrator` (`backend/continuous_auth.py`) constructs a 9-feature session vector and evaluates `IsolationForest`.
3. If `idle_seconds` exceeds the user/policy inactivity timeout (`POST /api/session/lock` or heartbeat threshold) or critical anomaly risk hits lock threshold, the database sets `user_sessions.session_status = 'LOCKED'`.
4. Subsequent API calls to protected endpoints trigger `enforce_active_session` (`backend/security.py`), which rejects requests with **HTTP 423 (Locked)** regardless of browser storage tampering.
5. Entering the owner's 6-digit Secure PIN at `POST /api/session/unlock` re-validates bcrypt PIN hash, logs the unlock event to `audit_logs`, and restores `session_status = 'ACTIVE'`.

---

## 4. Quantitative CARTA Risk Scoring & Zone Policy Resolution

![CARTA Risk & Policy Workflow](diagrams/diag_5_risk_policy_workflow.png)

1. `SecurityEventPipeline` (`backend/security_pipeline.py`) aggregates identity, device, behavioral, and optional network flow probabilities (`attack_probability = 1 - P(BENIGN)`).
2. Exact formulas in `backend/trust_risk_engine.py` compute Trust ($T$), Risk ($R$), Confidence ($C$), and `XAI` factor weights.
3. Policy engine resolves active rules from `trust_policies` + zone thresholds (`private: CHALLENGE >= 40`, `public: CHALLENGE >= 60`, `DENY >= 80`).
4. Every evaluation writes an immutable audit row (`policy_audit_logs` + `xai_decision_records`) with UTC timestamps formatted as `Asia/Kolkata` (`IST`) in admin consoles.

---

## 5. Dual-Phase AI/ML Training & Serving Methodology

![Dual-Phase ML Training Pipeline](diagrams/diag_4_ml_training_pipeline.png)

1. **Data Integrity First:** SHA-256 verification and duplicate/conflict/NaN auditing on `500,000` flows prior to any splitting.
2. **Leak-Free Partitioning:** Fixed stratified split (`70% Train / 15% Validation / 15% Untouched Test`, `random_state=42`). All scalers, imputers, masks, encoders, and SMOTE resampling (during CV audit) are fitted strictly inside training data.
3. **Phase I -> Phase II Progression:** Retaining `70` non-zero-variance raw features + `12` domain kinematic ratios (`82` total features) and Optuna TPE optimization (`45k -> 25k` tuning slice before full `350k` training) lifted `val.csv`-selected test accuracy from `92.36%` (`RFE-15 HistGradientBoosting`) to `96.72%` (`XGBoost + LightGBM + CatBoost Soft-Voting Ensemble`).
