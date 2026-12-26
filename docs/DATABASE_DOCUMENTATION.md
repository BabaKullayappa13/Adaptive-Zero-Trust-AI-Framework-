# Database Documentation

## 1. Dual-Engine Abstraction (`backend/database.py`)

`DatabaseConnection` automatically connects to **Neon Cloud PostgreSQL** (`psycopg3` + `AsyncConnectionPool`) when `DATABASE_URL` is valid, transparently resolving DNS via Cloudflare/Google RFC 8484 DoH (`backend/neon_network.py`) if local OS DNS fails (`[Errno 11001]`). If PostgreSQL is unreachable, `initialize()` safely falls back to local **SQLite** (`backend/zero_trust.db` via `aiosqlite`), executing `_ensure_tables()` statement-by-statement so multi-statement DDL blocks never fail under SQLite.

All timestamps are generated server-side in **UTC** (ISO-8601 timezone-aware strings) and formatted cleanly into **`Asia/Kolkata` (`IST`)** inside administrative views and PDF statements. Historical records missing timestamps render `"Unavailable"` instead of fabricated defaults.

---

## 2. Verified Schema Inventory (34 Relational Tables)

| Domain | Tables Created in `database.py` | Key Responsibilities |
|---|---|---|
| **Identity & Recovery** | `users`, `email_verification_tokens`, `pin_reset_tokens`, `password_reset_tokens` | Accounts, `password_hash`, `pin_hash` (`bcrypt`), email verified status, single-use hashed recovery tokens |
| **Session & Replay Defense** | `auth_sessions`, `user_sessions`, `user_devices`, `mfa_challenges`, `admin_sessions`, `revoked_tokens`, `rate_limit_buckets` | Active/locked JWT session states (`LOCKED` / `ACTIVE` / `REVOKED`), device fingerprints, 5-min single-use MFA rows, revoked `jti` set, brute-force throttles |
| **WebAuthn Scaffolding** | `webauthn_credentials`, `webauthn_challenges` | Schema prepared for future FIDO2 passkey co-factors |
| **Zero Trust & Telemetry** | `behavioral_patterns`, `login_history`, `audit_logs`, `trust_score_history`, `risk_score_history` | Kinematic baselines, sign-in logs, security audit events, historical trust/risk trajectory |
| **Policies & XAI** | `policy_decisions`, `trust_policies`, `policy_rules`, `policy_evaluations`, `policy_audit_logs`, `xai_decision_records` | Active policy definitions, evaluation logs, SHAP-aligned feature weights & plain-English narratives |
| **Hybrid Cloud & Prototypes** | `cloud_configurations`, `cloud_sync_logs`, `cloud_health_metrics`, `gateway_requests`, `federated_rounds`, `federated_participants`, `federated_models` | Hybrid-cloud zones, gateway request records (`is_simulation` boolean flag), local 4-node FedAvg round telemetry |
| **Threat Intel, Perf & Image** | `threat_indicators`, `performance_metrics`, `image_inference_records` | Threat category counters, API latency/accuracy telemetry, image upload dimension/entropy logs |
