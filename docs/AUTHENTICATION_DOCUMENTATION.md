# Authentication, PIN Lifecycle & Neon Auth Documentation

## 1. Password Security & Registration Validation

Every new account created via `POST /api/auth/register` enforces strict dual-layer password validation (React frontend checklist + FastAPI Pydantic validation):
1. Minimum **8 characters** in length.
2. At least **1 uppercase letter** (`A–Z`).
3. At least **1 lowercase letter** (`a–z`).
4. At least **1 numeric digit** (`0–9`).
5. At least **1 special character** (e.g., `@`, `#`, `$`, `%`, `&`, `!`, `*`).

- **Storage:** Passwords are hashed using **`bcrypt` (cost factor 12)**. Plaintext passwords are never logged, cached, or returned in API responses.
- **Verification Gating:** New registrations must verify email ownership via Neon Auth / `email_verification_tokens` before credential sign-in succeeds (`HTTP 403` otherwise).

---

## 2. Two-Stage Zero Trust Login & Blank-by-Default 6-Digit Secure PIN

1. **Stage 1 (`POST /api/auth/login`):**
   - Validates credentials, confirmed email status, account suspension/block flags, device fingerprint, and IP/location posture.
   - If the user's `users.pin_hash` is unset (`has_secure_pin=False`), mints a `15-minute` single-use `PIN_SETUP` token (backed by a **180-day enrollment eligibility window**, renewable via `POST /api/auth/request-pin-setup-token`) and redirects to `/setup-secure-pin`.
   - If a PIN exists, mints a single-use `MFA_VERIFY` row in `mfa_challenges` (5-minute TTL, max 5 failed attempts).
2. **Stage 2 (`POST /api/auth/login-mfa-complete`):**
   - Atomically marks the `mfa_challenges` row consumed (`UPDATE ... SET consumed_at = NOW() WHERE id = $1 AND consumed_at IS NULL`) to neutralize parallel replay attacks.
   - Verifies the 6-digit numeric PIN (`^\d{6}$`) against `users.pin_hash` (`bcrypt`).
   - Hardcoded or default sample PINs (such as early dev defaults) were completely removed; `/setup-secure-pin` loads **empty inputs** requiring manual confirmation.

---

## 3. Password Recovery & Self-Service Secure PIN Reset via Neon Auth OTP

- **Registration callback URLs (`POST /api/auth/register`):**
  - Neon Auth (Better Auth) rejects `/sign-up/email` requests that carry neither an absolute `callbackURL` nor an `Origin` header (`MISSING_ORIGIN`). Registration always sends both, resolved by the centralized `backend/auth_callback.py` utility.
  - The default callback destination is the trusted production frontend origin at `/login` (`https://v0-adaptive-zero-trust-ai-framework.vercel.app/login`). An optional `callback_url` / `callbackURL` request field is accepted only when it is an absolute HTTP(S) URL on an origin listed in `ALLOWED_ORIGINS` / `FRONTEND_URL`, targets `/login` or `/verify-email`, and contains no credentials, fragments, embedded whitespace, or control characters. Untrusted or malformed values are rejected with `400 Invalid callback URL`.
  - Production only trusts HTTPS application origins; `http://localhost` is accepted in development only. Leading/trailing whitespace is stripped, malformed URLs are rejected, and comma-separated `FRONTEND_URL` / `ALLOWED_ORIGINS` values are supported (the first trusted HTTPS origin wins). Approved preview deployments must be explicitly listed in `ALLOWED_ORIGINS`.
  - The frontend still owns OTP entry on `/verify-email` (then `/setup-secure-pin` when a PIN setup token is issued).
  - **Required Neon Console setting:** add the exact production origin under **Neon Console → Project → Auth → Configuration → Domains** (or run `neon neon-auth domain add https://v0-adaptive-zero-trust-ai-framework.vercel.app`). The stored allowlist is `neon_auth.project_config.trusted_origins`; when it is empty, Neon Auth returns `INVALID_ORIGIN` / `INVALID_CALLBACK_URL` for every non-localhost origin. The backend maps that to `502 Authentication provider rejected the application origin` and logs the provider code without secrets.
  - `/email-otp/request-password-reset` has the same origin requirement. `POST /api/auth/forgot-secure-pin` and `POST /api/auth/forgot-password` therefore send the trusted frontend `Origin` header (and an absolute `redirectTo` to `/reset-secure-pin` or `/auth/reset-password` for non-localhost production origins).
- **Forgot Password (`/auth/forgot-password`, `/auth/reset-password`):** Integrates directly with Neon Auth Email OTP verification (`emailOtp`) to send time-limited OTP recovery codes and invalidate tokens immediately upon password update.
- **Secure PIN Reset (`/forgot-secure-pin`, `/reset-secure-pin`):**
  1. `POST /api/auth/forgot-secure-pin` dispatches a **purpose-bound recovery OTP** through Neon Auth's `forget-password` Email OTP endpoint (`/email-otp/request-password-reset`). This is separate from registration OTPs (`email-verification`) and sign-in OTPs (`sign-in`). The endpoint only sends the OTP; it never verifies a code.
  2. Sending an OTP issues an opaque `HttpOnly` `pin_recovery_session` cookie bound to a pending `pin_reset_tokens` row for that user. The 30-second resend cooldown (`PIN_RECOVERY_COOLDOWN_SECONDS`) starts **only after Neon Auth confirms successful dispatch**; failed dispatches release the in-flight lock without consuming the cooldown. Requesting a new OTP invalidates all earlier recovery/reset sessions for the user.
  3. `POST /api/auth/verify-secure-pin-otp` requires the pending recovery cookie, checks expiry and per-session attempt limits (`PIN_RECOVERY_MAX_OTP_ATTEMPTS`), and validates the code with Neon Auth `/email-otp/check-verification-otp` using `type: "forget-password"`. On success the pending row is atomically upgraded to a cryptographically hashed, single-use `pin_reset_session` (10-minute TTL by default) and the new PIN form is shown.
  4. `/reset-secure-pin` calls `POST /api/auth/reset-secure-pin`, hashes the new 6-digit Secure PIN (`bcrypt`), consumes the verified reset session, and revokes all prior active JWT sessions (`user_sessions` + `revoked_tokens`).

---

## 4. Token Types, Session Binding & Administrator Separation

| Credential / Token | Issuer & Signing | Lifetime | Storage & Replay Defense |
|---|---|---|---|
| **User Access JWT** | FastAPI `security.py` (`HS256`) | Short-lived access window | `jti` checked against `revoked_tokens` and `user_sessions.session_status` |
| **Neon Auth JWT / Session** | Neon Auth (`RS256` / `EdDSA` JWKS) | Provider-managed | Validated via JWKS cache + same-origin BFF `/api/neon-auth/[...path]` |
| **PIN Setup Token** | FastAPI `security.py` (`HS256`) | **15 minutes** (renewable over **180-day** enrollment window) | Single-use scoped claim `purpose="pin_setup"`, user-bound |
| **PIN Reset Session** | FastAPI `main.py` | Short-lived single reset flow | `HttpOnly` cookie `pin_reset_session` + DB `pin_reset_tokens` |
| **Admin Console Cookie** | FastAPI `/api/admin/login` + BFF `/api/admin/login` | Admin session TTL | Dedicated `admin_sessions` table + role isolation blocking non-admin access (`HTTP 401/403`) |
