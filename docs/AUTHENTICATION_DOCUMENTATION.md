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

- **Forgot Password (`/auth/forgot-password`, `/auth/reset-password`):** Integrates directly with Neon Auth Email OTP verification (`emailOtp`) to send time-limited OTP recovery codes and invalidate tokens immediately upon password update.
- **Secure PIN Reset (`/forgot-secure-pin`, `/reset-secure-pin`):**
  1. Reuses **existing Neon Auth Sign-In OTP** (`/sign-in/email-otp`) without requiring external SMTP or Resend credentials.
  2. Submitting the received OTP to `POST /api/auth/verify-secure-pin-otp` verifies the Neon Auth OTP, records a cryptographically hashed single-use token in `pin_reset_tokens`, and issues an **`HttpOnly` `pin_reset_session` cookie** bound strictly to the authenticated user's verified identity.
  3. `/reset-secure-pin` calls `POST /api/auth/reset-secure-pin`, hashes the new 6-digit Secure PIN (`bcrypt`), marks the token consumed, and revokes all prior active JWT sessions (`user_sessions` + `revoked_tokens`).

---

## 4. Token Types, Session Binding & Administrator Separation

| Credential / Token | Issuer & Signing | Lifetime | Storage & Replay Defense |
|---|---|---|---|
| **User Access JWT** | FastAPI `security.py` (`HS256`) | Short-lived access window | `jti` checked against `revoked_tokens` and `user_sessions.session_status` |
| **Neon Auth JWT / Session** | Neon Auth (`RS256` / `EdDSA` JWKS) | Provider-managed | Validated via JWKS cache + same-origin BFF `/api/neon-auth/[...path]` |
| **PIN Setup Token** | FastAPI `security.py` (`HS256`) | **15 minutes** (renewable over **180-day** enrollment window) | Single-use scoped claim `purpose="pin_setup"`, user-bound |
| **PIN Reset Session** | FastAPI `main.py` | Short-lived single reset flow | `HttpOnly` cookie `pin_reset_session` + DB `pin_reset_tokens` |
| **Admin Console Cookie** | FastAPI `/api/admin/login` + BFF `/api/admin/login` | Admin session TTL | Dedicated `admin_sessions` table + role isolation blocking non-admin access (`HTTP 401/403`) |
