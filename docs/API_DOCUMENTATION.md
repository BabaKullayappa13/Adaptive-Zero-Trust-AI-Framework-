# API Documentation

All endpoints are served by FastAPI (`backend/main.py`, interactive OpenAPI available at `/docs` and `/redoc`) alongside Same-Origin Next.js BFF proxies under `frontend/app/api/`. Protected routes enforce Bearer JWT / `HttpOnly` session authentication, active `user_sessions` HTTP 423 checks, or administrator role verification.

---

## 1. Next.js BFF Handlers (`frontend/app/api/`)

| Route | Purpose |
|---|---|
| `POST /api/admin/login` | Proxies admin credentials to FastAPI and sets `HttpOnly` admin cookie |
| `POST /api/admin/logout` | Clears admin cookie and invalidates backend `admin_sessions` row |
| `* /api/neon-auth/[...path]` | Same-origin BFF proxy to Neon Auth server with CSRF and DNS resilience |

---

## 2. Health & Diagnostics

| Method & Path | Access | Description |
|---|---|---|
| `GET /health`, `GET /api/health` | Public | Core service liveness & model load status |
| `GET /health/db`, `GET /api/health/db` | Public | PostgreSQL / SQLite connection check |
| `GET /health/jwks`, `GET /api/health/jwks` | Public | Neon Auth JWKS fetch & key status |
| `GET /health/neon-auth`, `GET /api/health/neon-auth` | Public | Neon Auth connectivity & DoH status |
| `GET /health/admin`, `GET /api/health/admin` | Public | Admin subsystem readiness probe |

---

## 3. Authentication, MFA & PIN Recovery

| Method & Path | Access | Description |
|---|---|---|
| `POST /api/auth/register` | Public (Rate-Limited) | Validates 5-rule strong password, creates user, dispatches verification |
| `POST /api/auth/verify-email` | Public | Confirms email verification token |
| `GET /api/auth/check-verification` | Public / Token | Queries account email verification state |
| `POST /api/auth/resend-email-verification` | Public (Rate-Limited) | Re-issues verification dispatch |
| `POST /api/auth/login` | Public (Rate-Limited) | Stage 1 credential check -> mints `MFA_VERIFY` challenge or `PIN_SETUP` token |
| `POST /api/auth/login-mfa-complete` | Challenge Token | Stage 2 single-use 6-digit PIN verification -> issues JWT & `user_sessions` |
| `POST /api/auth/mfa/challenge-verify` | Challenge Token | Verifies active MFA challenge state |
| `POST /api/auth/setup-secure-pin` | `PIN_SETUP` Token | Sets initial user-chosen bcrypt 6-digit Secure PIN |
| `POST /api/auth/request-pin-setup-token` | Authenticated / Eligible | Issues fresh 15-min setup token within 180-day window |
| `GET /api/auth/secure-pin-status` | User JWT | Returns whether Secure PIN is configured (`has_secure_pin`) |
| `POST /api/auth/verify-secure-pin` / `verify-pin` | User JWT | Verifies current 6-digit PIN for sensitive actions |
| `POST /api/auth/change-secure-pin` / `pin/setup` | User JWT | Rotates 6-digit Secure PIN after current PIN check |
| `POST /api/auth/forgot-secure-pin` | Public (Rate-Limited) | Initiates Neon Auth Sign-In OTP PIN reset flow |
| `POST /api/auth/verify-secure-pin-otp` | Public (Rate-Limited) | Verifies Neon Auth OTP & sets `HttpOnly` `pin_reset_session` cookie |
| `POST /api/auth/reset-secure-pin` | `pin_reset_session` Cookie | Updates bcrypt PIN hash & revokes active sessions |
| `POST /api/auth/forgot-password` / `verify-reset-otp` / `reset-password` | Public / Verified OTP | Neon Auth OTP password recovery flow |
| `POST /api/auth/refresh` | Refresh Token | Refreshes short-lived JWT access token |
| `GET /api/auth/me` | User JWT | Returns authenticated user profile & metadata |
| `POST /api/auth/logout` | User JWT | Revokes JWT `jti` and closes active session |

---

## 4. Continuous Auth, Zero Trust, Session Lock & User Profile

| Method & Path | Access | Description |
|---|---|---|
| `POST /api/continuous/events` | User JWT (Active) | Ingests anonymized DOM behavioral kinematics & runs Isolation Forest |
| `POST /api/continuous/step-up` | User JWT | Evaluates step-up MFA challenge status |
| `GET /api/continuous/status` | User JWT | Current continuous trust/risk stream status |
| `GET /api/trust/score/{user_id}` | Owner or Admin | Returns computed Trust/Risk breakdown (`403` on cross-user) |
| `POST /api/security/recalculate` / `trust/recalculate` | User JWT (Active) | Recomputes contextual Trust & Risk scores |
| `POST /api/zero-trust/evaluate-request` | Authenticated | Evaluates request context against zone & DB policies |
| `GET /api/zero-trust/control-panel` | Authenticated | Returns Zero Trust decision telemetry |
| `GET /api/dashboard/summary` / `command-center` | Authenticated | User/role-scoped dashboard metrics |
| `GET /api/user/profile` / `PUT /api/user/profile` | User JWT (Active) | Read/update authenticated profile & preferences |
| `GET /api/user/sessions` / `POST /api/user/sessions/revoke` | User JWT (Active) | Inspect or terminate user sessions |
| `GET /api/user/devices` | User JWT (Active) | Lists registered devices & trust scores |
| `POST /api/user/settings/inactivity` | User JWT (Active) | Updates user session idle lock window |
| `POST /api/session/heartbeat` | User JWT | Heartbeat tick + idle timeout enforcement (`HTTP 423` if locked) |
| `POST /api/session/lock` | User JWT | Immediately locks active session (`LOCKED`) |
| `POST /api/session/unlock` | User JWT | Verifies 6-digit PIN & restores `ACTIVE` session |
| `GET /api/security/events` | Authenticated (Scoped) | Returns security events scoped to requester |
| `GET /api/audit/logs` / `/api/audit/logs/{user_id}` | Owner or Admin | User audit activities (UTC stored, IST rendered) |

---

## 5. Administrator Operations, Policies, Threat Simulation & AI Monitoring

| Method & Path | Access | Description |
|---|---|---|
| `POST /api/admin/login` / `logout` | Admin Auth | Authenticates SOC admin & manages `admin_sessions` |
| `GET /api/admin/metrics/summary` / `auth-stats` / `timeseries` | Admin Only | Aggregated KPIs, login ratios, and persisted time-series |
| `GET /api/admin/users` / `DELETE /api/admin/users/{user_id}` | Admin Only | User directory search & lifecycle deletion |
| `POST /api/admin/users/{id}/suspend\|restore\|block\|unblock\|revoke-sessions` | Admin Only | Enforces account quarantine and emergency session revocation |
| `GET /api/admin/sessions` / `POST /api/admin/sessions/{id}/revoke` | Admin Only | Live Session Inventory & targeted revocation |
| `GET /api/admin/security-events` / `attempts` | Admin Only | Global security alerts and failed-login attempts |
| `GET /api/admin/reports/activity-statement` | Admin Only | Generates formatted plain-English PDF statements (`pdf_report.py`) |
| `GET /api/policies` / `active` / `POST /api/policies` / `PUT\|DELETE /api/policies/{id}` | Authenticated Read / Admin Write | Manages `trust_policies` rules |
| `GET /api/policies/audit` / `audit/stats` | Authenticated / Admin | Persisted policy enforcement audit history |
| `POST /api/simulation/scenario` | Admin Only | Executes Threat Simulation (`is_simulation=true`) through live Zero Trust PEP/PDP |
| `GET /api/admin/ai-monitoring/overview` / `events` / `POST train\|reload` | Admin Only | AI model registry, evaluation metrics, & model reload |
| `POST /api/admin/ai-monitoring/image-classify` / `GET image-overview\|history\|evaluation` | Admin Only | Image upload telemetry & Pillow/entropy inspection (`Evaluation dataset unavailable`) |

---

## 6. Explainable AI, Federated Prototype, Hybrid Cloud & Research Evaluation

| Method & Path | Access | Description |
|---|---|---|
| `POST /api/explainability/decision` / `feature-importance` / `GET history` | Authenticated | Persisted SHAP-aligned 9-factor attributions (`xai_decision_records`) |
| `POST /api/federated/rounds/simulation/run` / `POST rounds` / `GET history` / `models` | Authenticated / Admin | Local 4-partition FedAvg simulation telemetry |
| `GET /api/cloud/topology` / `active` / `{id}/health` / `gateway/telemetry` / `POST verify-access\|failover\|gateway/request\|gateway/test-evaluate` | Authenticated / Admin | Scoped hybrid-cloud gateway simulation (`is_simulation=true`) |
| `GET /api/research/metrics/latest` / `dashboard/summary` / `threats/summary` / `baseline-comparison/report` / `compliance-score` / `behavioral-accuracy` / `GET /api/threats/intelligence` | Authenticated | Dual-phase ML artifacts (`evaluation_results.json`), threat breakdown, & research honesty state |
