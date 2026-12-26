# Zero Trust Security Model & Policy Enforcement

## 1. Quantitative Trust & Risk Formulation (`backend/trust_risk_engine.py`)

Both continuous session checks and API request evaluations compute bounded Trust $T \in [0, 100]$ and Risk $R \in [0, 100]$ scores using explicit multi-signal weights verified in `backend/trust_risk_engine.py`:

### Dynamic Trust Score ($T$)
- Base baseline: `+50.0`
- Successful historical logins ($L_{ok}$): `min(20.0, 4.0 * L_ok)`
- Trusted device score ($T_{dev}$): `0.2 * T_dev` (up to `+20.0`)
- Behavioral consistency ($B_{cons}$): `0.2 * B_cons` (up to `+20.0`)
- Verified 6-digit Secure PIN ($I_{pin}$): `+15.0`
- Normal active duration ($d > 3$ min): `min(10.0, 1.5 * d)`
- Matched User-Agent ($I_{ua}$) & Geolocation ($I_{loc}$): `+7.5 + 7.5`
- Penalties: Isolation Forest anomaly (`-0.35 * A_IF`) and recent failures (`-min(30.0, 10.0 * F_fail)`)
- Result clamped strictly to `[0.0, 100.0]`

### Dynamic Risk Score ($R$)
- Base residual noise: `+5.0`
- Unrecognized device ($I_{new\_dev}$): `+25.0`
- User-Agent mismatch ($I_{ua}$): `+15.0`
- IP anomaly ($I_{ip}$): `+15.0`
- Geolocation drift ($I_{loc}$): `+15.0`
- Keystroke / Mouse deviation ($D_{ks}, D_{ms}$): `min(20.0, 0.2 * D_ks)` + `min(20.0, 0.2 * D_ms)`
- Isolation Forest / Classifier threat intensity ($A_{IF}$): `min(35.0, 0.35 * A_IF)`
- Failed attempts ($F_{fail}$): `min(30.0, 10.0 * F_fail)`
- Extended idle ($idle > 300\text{s}$): `min(15.0, 2.0 * (idle / 60))`
- High-risk VPN/Proxy ($I_{vpn}$): `+15.0`
- Impossible travel anomaly ($I_{travel}$): `+35.0`
- PIN verification mitigation ($I_{pin}$): `-25.0`
- Result clamped strictly to `[0.0, 100.0]`

---

## 2. Zone-Aware Decision Thresholds (`ALLOW` / `CHALLENGE` / `DENY`)

`SecurityEventPipeline` (`backend/security_pipeline.py`) and `ZeroTrustPolicyEngine` (`backend/zero_trust_policy.py`) evaluate normalized signals against both configured DB policies (`trust_policies`) and zone thresholds:

| Policy Outcome | Trigger Condition | Enforcement Action |
|---|---|---|
| **`DENY`** | $R \ge 80$, or `impossible_travel = True`, or `failed_attempts >= 5`, or explicit DENY policy match | Terminate active JWT session (`REVOKED`), emit HTTP `401` / block access, record high-severity `audit_logs` & `policy_audit_logs` |
| **`CHALLENGE`** | $R \ge \tau_{env}$ ($\tau_{private} = 40$, $\tau_{public} = 60$), unrecognized device, unverified MFA, or $A_{IF} \ge 50$ | Restrict session / force re-authentication or Secure PIN unlock (`HTTP 423`), **never** silently grants access |
| **`ALLOW`** | $R < \tau_{env}$, trusted identity, active unrevoked/unlocked session | Permit access while continuing background heartbeat monitoring and XAI audit logging |

---

## 3. Web, Transport & Session Hardening Controls (`backend/security.py`, `backend/main.py`)

- **Strict Role Separation:** Administrator console tokens are stored in `HttpOnly` signed cookies validated against `admin_sessions`. Standard operator JWTs cannot invoke `/api/admin/*` (`HTTP 401/403`).
- **Fail-Closed HTTP 423 Lock Enforcement:** `enforce_active_session` checks persistent `user_sessions.session_status` on protected calls; clearing browser storage cannot clear a `LOCKED` session.
- **CSRF & Header Protection:** Origin/Referer verification guards state-changing cookie requests alongside `Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and a `12 MB` request cap.
- **SQL-Backed Rate Limiting (`backend/rate_limiter.py`):** Persists rate windows and temporary blocks inside `rate_limit_buckets`, preventing brute-force probing across login, OTP, and PIN endpoints.
