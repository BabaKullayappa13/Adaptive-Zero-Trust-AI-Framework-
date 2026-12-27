"""
Academic Chapters 4, 5, and 6 for the B.Tech Major Project Report:
Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security.
"""

CHAPTER_4 = {
    "title": "CHAPTER 4: SYSTEM REQUIREMENTS",
    "sections": [
        {
            "id": "4.1",
            "title": "Hardware Requirements",
            "content": (
                "The framework is designed for lightweight full-stack execution on standard developer workstations while "
                "supporting 500,000-flow offline CICIDS2017 model training and sub-millisecond online inference. Table 4.1 "
                "details the minimum and recommended hardware profiles validated during implementation."
            ),
            "table_ref": "table_4_1",
        },
        {
            "id": "4.2",
            "title": "Software Requirements & Verified Dependency Stack",
            "content": (
                "Table 4.2 inventories the exact verified software runtimes, frameworks, cryptographic primitives, "
                "database drivers, and machine learning packages resolved from `backend/requirements.txt`, "
                "`frontend/package.json`, and the active Python/Node environments."
            ),
            "table_ref": "table_4_2",
        },
        {
            "id": "4.3",
            "title": "Programming Languages",
            "content": (
                "- Python (Backend `3.12+` virtual environment / System `3.14` tooling): Powers FastAPI HTTP endpoints, "
                "asynchronous psycopg/aiosqlite persistence, cryptographic JWT/bcrypt security logic, scikit-learn ML pipelines, "
                "SHAP-aligned XAI computation, and ReportLab PDF statement synthesis.\n"
                "- TypeScript (`^5.3.3`) & TSX: Enforces strict compile-time typing across all 37 Next.js App Router pages, "
                "custom continuous telemetry trackers, Zustand state stores, and Recharts dashboards.\n"
                "- SQL (PostgreSQL 16 Dialect & SQLite 3 Compatibility Layer): Defines normalized relational tables, parameterized "
                "queries, and idempotent startup schema creation across dual database backends."
            ),
        },
        {
            "id": "4.4",
            "title": "Frameworks and Libraries",
            "content": (
                "- Backend API & Validation: FastAPI `0.115.6`, Uvicorn `0.34.0`, Pydantic `2.10.5`, HTTPX `>=0.28.1`.\n"
                "- Cryptography & Identity: PyJWT `2.8.0` (HS256 + RS256/EdDSA JWKS verification), Passlib `1.7.4` with "
                "bcrypt `4.0.1`, cryptography `>=43.0.0`, PyOTP `2.9.0`.\n"
                "- Machine Learning & Data Engineering: scikit-learn `1.6.1`, XGBoost `3.5.0`, LightGBM `4.7.0`, CatBoost `1.2.10`, Optuna `5.1.0`, NumPy `2.1.3`, Pandas `2.2.3`, joblib `1.3.2`, "
                "Pillow `>=10.0.0`.\n"
                "- Frontend Interface: Next.js `14.2.35`, React `18.2`, Tailwind CSS `3.3.6`, Zustand `4.4.1`, Axios `1.6.2`, "
                "Recharts `2.10.3`, SWR `2.2.4`, date-fns `2.30.0`, Lucide Icons `0.294.0`."
            ),
        },
        {
            "id": "4.5",
            "title": "Database Requirements",
            "content": (
                "Primary persistence targets managed Neon Cloud PostgreSQL accessed via asynchronous `psycopg` `3.2.3` and "
                "`psycopg-pool` `3.2.6` connection pooling with TLS SSL verification and Cloudflare DNS-over-HTTPS (DoH) "
                "fallback resolution. When cloud database connectivity is unavailable in offline development environments, "
                "`DatabaseManager` transitions seamlessly to local asynchronous SQLite (`backend/zero_trust.db`) via "
                "`aiosqlite >= 0.20.0`, rewriting PostgreSQL `$1`/`%s` positional placeholders and DDL syntax automatically."
            ),
        },
        {
            "id": "4.6",
            "title": "Development and Verification Environment",
            "content": (
                "Development, compilation, and automated verification were conducted on Microsoft Windows 11 with Node.js "
                "runtime tooling, Next.js production optimization (`npm run build`), Python pytest (`>=8.3.4`, `pytest-asyncio "
                ">=0.25.2`), and Playwright (`^1.59.1` Chromium) executing end-to-end specs against local FastAPI and Next.js "
                "servers connected to Neon PostgreSQL."
            ),
        },
        {
            "id": "4.7",
            "title": "Functional Requirements",
            "content": (
                "Table 4.3 specifies the primary functional requirements verified across authentication, continuous monitoring, "
                "AI risk scoring, policy enforcement, and SOC administration."
            ),
            "table_ref": "table_4_3",
        },
        {
            "id": "4.8",
            "title": "Non-Functional Requirements",
            "content": (
                "Table 4.4 captures security, reliability, latency, explainability, and maintainability guarantees enforced across "
                "the codebase."
            ),
            "table_ref": "table_4_4",
        },
    ],
}

CHAPTER_5 = {
    "title": "CHAPTER 5: SYSTEM DESIGN",
    "sections": [
        {
            "id": "5.1",
            "title": "Overall 4-Tier System Architecture",
            "content": (
                "As illustrated in Figure 5.1, the system decouples concerns across four defense-in-depth tiers: (1) Next.js 14.2 "
                "Client Presentation and DOM Continuous Telemetry Agent; (2) Same-Origin Next.js BFF Proxy and FastAPI Policy "
                "Enforcement Point applying CSRF origin checks, HTTP security headers, rate limiting, and session lock gating; "
                "(3) Policy Decision Point uniting dynamic trust equations, Isolation Forest behavioral scoring, 17-class "
                "Optuna-tuned Soft-Voting threat classification (XGBoost + LightGBM + CatBoost), and SHAP-aligned XAI attribution; and (4) Persistent Storage and "
                "Identity Federation backed by Neon PostgreSQL, Neon Auth, SQLite fallback, and serialized ML artifact bundles."
            ),
            "figure_ref": "fig_5_1_system_architecture.png",
        },
        {
            "id": "5.2",
            "title": "Proposed Framework Enforcement Pipeline",
            "content": (
                "Figure 5.2 depicts the `SecurityEventPipeline` sequence governing every evaluated session or request event: "
                "Action Context Ingestion -> Behavioral & Flow Telemetry Extraction -> Dual-AI Risk Evaluation -> Trust/Risk Score "
                "Computation -> Private/Public Zero Trust Policy Resolution (`ALLOW`, `CHALLENGE`, or `DENY`) -> Persistent "
                "Observability Storage across `xai_decision_records`, `gateway_requests`, `policy_audit_logs`, and `audit_logs`."
            ),
            "figure_ref": "fig_5_2_framework_pipeline.png",
        },
        {
            "id": "5.3",
            "title": "Data Flow Diagrams (Level 0 and Level 1)",
            "content": (
                "Figure 5.3 models the Level 0 Context DFD across external entities (Operator User, Security Administrator, "
                "Neon Auth IdP, and Neon PostgreSQL / Hybrid Nodes). Figure 5.4 decomposes internal processes into Identity & MFA "
                "(1.0), Continuous Auth (2.0), AI & ML Engine (3.0), Policy & Risk Scoring (4.0), Gateway & Simulation Lab (5.0), "
                "and Audit & PDF Reporting (6.0) mapped across data stores D1 through D5."
            ),
            "figure_refs": ["fig_5_3_dfd_level_0.png", "fig_5_4_dfd_level_1.png"],
        },
        {
            "id": "5.4",
            "title": "UML Use Case Diagram",
            "content": (
                "Figure 5.5 captures functional boundaries across four actors. Operators interact with registration, email "
                "verification, password + PIN MFA, session unlock, continuous behavioral dashboards, user audit activities, and "
                "self-service password/PIN resets. Administrators control user governance, policy CRUD, live threat feed search, "
                "controlled threat simulations, PDF statement exports, and ML pipeline triggers."
            ),
            "figure_ref": "fig_5_5_use_case_diagram.png",
        },
        {
            "id": "5.5",
            "title": "UML Activity Diagram",
            "content": (
                "Figure 5.6 traces operational branching through strong-password validation, email verification enforcement, "
                "two-stage PIN MFA, continuous DOM signal collection, inactivity threshold detection triggering HTTP 423 locks, "
                "and adaptive ALLOW / CHALLENGE / DENY policy transitions."
            ),
            "figure_ref": "fig_5_6_activity_diagram.png",
        },
        {
            "id": "5.6",
            "title": "UML Sequence Diagram",
            "content": (
                "Figure 5.7 details cross-tier chronological message exchanges spanning Next.js UI, BFF/FastAPI PEP, "
                "Dual-AI PDP, Neon Auth OTP endpoints, and PostgreSQL state commits from initial login through continuous "
                "heartbeat scoring and administrative auditing."
            ),
            "figure_ref": "fig_5_7_sequence_diagram.png",
        },
        {
            "id": "5.7",
            "title": "Entity-Relationship (ER) Diagram",
            "content": (
                "Figure 5.8 depicts core relational cardinalities centered on `users`, linking `user_sessions`, `user_devices`, "
                "`mfa_challenges`, `pin_reset_tokens`, `xai_decision_records`, `audit_logs`, `trust_policies`, and "
                "`gateway_requests` / `federated_rounds` via explicit UUID/integer keys and lifecycle timestamps."
            ),
            "figure_ref": "fig_5_8_er_diagram.png",
        },
        {
            "id": "5.8",
            "title": "Authentication & Secure PIN Recovery Workflow",
            "content": (
                "Figure 5.9 illustrates the hardened self-service Secure PIN Reset flow reusing existing Neon Auth Sign-In OTP "
                "infrastructure without requiring external SMTP/Resend secrets. After `/api/auth/forgot-secure-pin` dispatches "
                "the OTP, `/api/auth/verify-secure-pin-otp` verifies the code against Neon Auth, establishes an HttpOnly "
                "`pin_reset_session` server cookie tied strictly to the verified user, and redirects directly to `/reset-secure-pin` "
                "to bcrypt-hash the new 6-digit PIN and revoke stale active sessions."
            ),
            "figure_ref": "fig_5_9_auth_and_pin_recovery_workflow.png",
        },
        {
            "id": "5.9",
            "title": "AI/ML Risk Scoring & Hybrid Cloud ZTA Workflow",
            "content": (
                "Figure 5.10 shows how Isolation Forest behavioral anomaly probability, XGBoost + LightGBM + CatBoost Soft-Voting "
                "multi-class threat classification, and contextual indicators feed Private Core versus Public Cloud Zero Trust policy evaluators "
                "prior to generating XAI attributions and persistence records."
            ),
            "figure_ref": "fig_5_10_ml_and_zta_workflow.png",
        },
        {
            "id": "5.10",
            "title": "Database Design and Schema Specifications",
            "content": (
                "The persistence layer (`backend/database.py`) manages 34 normalized relational tables initialized idempotently at "
                "startup (using `CREATE TABLE IF NOT EXISTS` statements executed individually for SQLite compatibility and safely "
                "on PostgreSQL). Table 5.1 outlines the primary entities governing identity, continuous sessions, AI auditing, and "
                "hybrid cloud telemetry."
            ),
            "table_ref": "table_5_1",
        },
        {
            "id": "5.11",
            "title": "Module Architecture Overview",
            "content": (
                "The platform is organized into cohesive backend service modules (`main.py`, `security.py`, `database.py`, "
                "`ml_dataset_pipeline.py`, `ml_base_paper_models.py`, `ml_model_training.py`, `explainable_ai.py`, `hybrid_cloud.py`, "
                "`federated_learning.py`, `image_classifier.py`, `neon_network.py`, `continuous_auth.py`, `trust_risk_engine.py`, "
                "`pdf_report.py`) paired with modular Next.js App Router pages (37 page routes), same-origin BFF route handlers "
                "(`/api/neon-auth/*`, `/api/admin/*`), and shared UI utilities (`frontend/lib/`)."
            ),
        },
    ],
}

CHAPTER_6 = {
    "title": "CHAPTER 6: METHODOLOGY AND IMPLEMENTATION",
    "sections": [
        {
            "id": "6.1",
            "title": "Module Inventory Overview",
            "content": (
                "Table 6.1 summarizes all 15 functional modules verified within the codebase before detailing each module's "
                "purpose, working procedure, inputs/outputs, technologies, implementation specifics, and security controls."
            ),
            "table_ref": "table_6_1",
        },
        {
            "id": "6.2",
            "title": "Module 1 — User Registration & Strong Password Enforcement",
            "content": (
                "1. Purpose: Provision verified operator accounts while preventing weak passwords from entering the ecosystem.\n"
                "2. Working Procedure: Frontend (`frontend/src/app/auth/register/page.tsx`) renders a live 5-rule complexity "
                "checklist (uppercase, lowercase, digit, special character, minimum 8 chars) plus strength classification "
                "(Weak/Medium/Strong) and Confirm Password check. Submission posts to `/api/auth/register`, where Pydantic and "
                "`validate_strong_password()` re-enforce all 5 checks server-side.\n"
                "3. Input and Output: Input: `{email, name, password, confirm_password}`; Output: HTTP 201 confirmation + "
                "email verification dispatch status (no plaintext password or token logged).\n"
                "4. Technologies Used: Next.js 14 React forms, FastAPI Pydantic models, Neon Auth sign-up proxy, Passlib bcrypt.\n"
                "5. Implementation Details: Bcrypt cost factor 12 hashes passwords safely (`hash_password`), preserving legacy "
                "users' login compatibility while enforcing rules on new registrations and password resets.\n"
                "6. Security Considerations: Prevents client-only validation bypass via mandatory backend checks and rejects "
                "duplicate emails cleanly without leaking internal database errors."
            ),
        },
        {
            "id": "6.3",
            "title": "Module 2 — Neon Auth Identity Verification & Email OTP Delivery",
            "content": (
                "1. Purpose: Delegate cryptographic verification emails and OTP challenges reliably via Neon Auth.\n"
                "2. Working Procedure: `neon_auth_integration.py` constructs exact `/email-otp/send-verification-otp`, "
                "`/sign-in/email-otp`, `/email-otp/verify-email`, and `/email-otp/reset-password` calls routed over HTTPX with "
                "automatic Cloudflare DoH DNS resolution fallback when local OS resolvers fail.\n"
                "3. Input and Output: Input: `{email, type, otp?}`; Output: Managed OTP dispatch confirmation or validated Neon JWT.\n"
                "4. Technologies Used: HTTPX async client, Neon Auth BetterAuth endpoints, JWKS RS256/EdDSA public key verifier.\n"
                "5. Implementation Details: JWKS keys fetched from `.well-known/jwks.json` verify Neon-issued signatures without "
                "blindly decoding unverified claims (`security.py`).\n"
                "6. Security Considerations: Explicit `NeonDNSResolutionError` reporting surfaces outages transparently rather "
                "than silently bypassing authentication."
            ),
        },
        {
            "id": "6.4",
            "title": "Module 3 — Login & Two-Stage Adaptive MFA Workflow",
            "content": (
                "1. Purpose: Guarantee multi-factor authentication completion before minting full session tokens.\n"
                "2. Working Procedure: Stage 1 (`/api/auth/login`) validates email verification status, password hash, and risk "
                "context, issuing a short-lived `MFA_VERIFY` challenge JWT (`mfa_challenges` row). Stage 2 (`/api/auth/login-mfa-complete`) "
                "verifies the user's 6-digit Secure PIN atomically (`consumed_at IS NULL`) and returns full access/refresh JWTs.\n"
                "3. Input and Output: Input: `{email, password}` followed by `{challenge_token, pin}`; Output: `{access_token, "
                "refresh_token, session_id, trust_score, risk_score}` or `{pin_setup_required, setup_token}`.\n"
                "4. Technologies Used: PyJWT (`HS256`), bcrypt PIN verification, atomic PostgreSQL/SQLite updates.\n"
                "5. Implementation Details: `mfa_challenges` enforces maximum attempt lockouts (`attempt_count < max_attempts`).\n"
                "6. Security Considerations: Prevents skipping PIN entry via short-lived challenge tokens restricted exclusively to "
                "MFA completion (`token_use='challenge'`)."
            ),
        },
        {
            "id": "6.5",
            "title": "Module 4 — Secure 6-Digit PIN Setup & Self-Service Neon Auth PIN Reset",
            "content": (
                "1. Purpose: Enforce zero-default user-selected 6-digit Secure PINs and provide self-service PIN recovery via Neon Auth.\n"
                "2. Working Procedure: Unenrolled users receive a 15-minute `PIN_SETUP` challenge token within a 6-month onboarding "
                "window (with `/api/auth/refresh-pin-setup-token` re-issuance). Setup (`/setup-secure-pin`) initializes blank inputs "
                "requiring confirmation. For PIN resets (`/forgot-secure-pin`), backend verifies identity, triggers Neon Auth Sign-In "
                "OTP (`/verify-secure-pin-otp`), sets an `HttpOnly` `pin_reset_session` cookie bound to `pin_reset_tokens`, and "
                "redirects automatically to `/reset-secure-pin`.\n"
                "3. Input and Output: Input: `{email}` -> `{email, otp}` -> `{new_pin, confirm_pin}`; Output: HttpOnly session "
                "binding followed by bcrypt PIN update.\n"
                "4. Technologies Used: Next.js BFF cookie forwarding, Neon Auth Sign-In OTP, `pin_reset_tokens` single-use rows.\n"
                "5. Implementation Details: Eliminates any external SMTP/Resend prerequisite for PIN resets while guaranteeing the "
                "user identity cannot be spoofed from frontend fields.\n"
                "6. Security Considerations: Consumes the reset token atomically, revokes active JWTs/sessions upon PIN update, and "
                "never renders or logs default PIN strings."
            ),
        },
        {
            "id": "6.6",
            "title": "Module 5 — Forgot Password Recovery Flow",
            "content": (
                "1. Purpose: Enable secure password recovery without leaking email registration existence.\n"
                "2. Working Procedure: `/auth/forgot-password` invokes `/api/auth/forgot-password` -> Neon Auth `forget-password` OTP; "
                "Step 2 verifies OTP (`/verify-reset-otp`); Step 3 enforces 5-rule strong password validation before calling Neon Auth "
                "`reset-password` and updating local hashes.\n"
                "3. Input and Output: Input: `{email}` -> `{email, otp}` -> `{new_password, confirm_password}`; Output: Generic "
                "non-enumerating status messages.\n"
                "4. Technologies Used: Neon Auth Email OTP API, strong password validator, rate-limit buckets.\n"
                "5. Implementation Details: Applies uniform response phrasing across registered and unregistered emails.\n"
                "6. Security Considerations: Enforces rate limits, single-use OTP consumption, and post-reset session revocation."
            ),
        },
        {
            "id": "6.7",
            "title": "Module 6 — Continuous Authentication & Browser Behavioral Telemetry",
            "content": (
                "1. Purpose: Detect mid-session hijacking or anomalous operator drift continuously after initial login.\n"
                "2. Working Procedure: `frontend/src/lib/behaviorTracker.ts` samples DOM keystroke flight intervals, pointer movement "
                "velocity, tab focus changes, and idle duration asynchronously, posting batches to `/api/continuous/events`.\n"
                "3. Input and Output: Input: Normalized numerical feature deltas (no raw keystroke characters); Output: Updated "
                "trust_score, risk_score, and decision status (`ALLOW` / `CHALLENGE`).\n"
                "4. Technologies Used: TypeScript event listeners, Zustand state sync, FastAPI background processing.\n"
                "5. Implementation Details: Updates `behavioral_patterns` baselines and `trust_score_history` continuously.\n"
                "6. Security Considerations: Privacy-preserving kinematic aggregation avoids capturing sensitive text typed by users."
            ),
        },
        {
            "id": "6.8",
            "title": "Module 7 — Inactivity Session Lock (HTTP 423) & Re-Authentication",
            "content": (
                "1. Purpose: Automatically suspend idle or risky sessions before unattended workstation abuse occurs.\n"
                "2. Working Procedure: `/api/session/heartbeat` tracks `last_activity_at` and server-side idle thresholds. Exceeding "
                "threshold transitions `session_status='LOCKED'`, causing protected routes to return HTTP `423 Locked`. The global "
                "frontend interceptor renders the `Session Inactive & Locked` modal requiring the user's 6-digit Secret PIN via "
                "`/api/session/unlock`.\n"
                "3. Input and Output: Input: `{session_id, pin}`; Output: HTTP 200 session unlock or HTTP 401/429 invalid PIN rejection.\n"
                "4. Technologies Used: FastAPI HTTP 423 dependency guard, React modal overlay, bcrypt PIN verification.\n"
                "5. Implementation Details: Wrong PINs trigger failed-attempt increments while valid PINs restore access cleanly.\n"
                "6. Security Considerations: Enforced strictly server-side (`enforce_active_session`); clearing local storage cannot "
                "unlock a locked server session."
            ),
        },
        {
            "id": "6.9",
            "title": "Module 8 — Dynamic Zero Trust Policy & Risk Scoring Engine",
            "content": (
                "1. Purpose: Translate multi-signal scores and workload context into deterministic access control outcomes.\n"
                "2. Working Procedure: Computes weighted risk and trust scores across device posture, authentication age, behavioral "
                "anomaly, and network threat probability. Evaluates rules against resource sensitivity (`PRIVATE` vs `PUBLIC` cloud).\n"
                "3. Input and Output: Input: User/session telemetry + policy thresholds; Output: `{decision: ALLOW|CHALLENGE|DENY, "
                "reasons, risk_score, trust_score}`.\n"
                "4. Technologies Used: Python PDP rule engine, `trust_policies` & `policy_rules` database tables.\n"
                "5. Implementation Details: Ensures `CHALLENGE` never silently grants administrative access or bypasses verification.\n"
                "6. Security Considerations: Default-deny posture when trust drops below critical policy thresholds or active policies mandate DENY."
            ),
        },
        {
            "id": "6.10",
            "title": "Module 9 — Machine Learning Anomaly & Intrusion Detection Engine",
            "content": (
                "1. Purpose: Provide dual-stream AI threat detection over behavioral telemetry and 78-feature CICIDS2017 network flows.\n"
                "2. Working Procedure: `ml_model_training.py` and `ml_dataset_pipeline.py` pair an Isolation Forest (`n_estimators=120`) for unsupervised behavioral drift "
                "with a leak-free 82-feature pipeline (70 non-zero-variance CICFlowMeter features + 12 deterministic kinematic ratios) and Optuna-tuned "
                "Soft-Voting Ensemble (`XGBoost + LightGBM + CatBoost`) trained over 350,000 flows and validated strictly on 75,000/75,000 splits.\n"
                "3. Input and Output: Input: Behavioral vector or 78-dim network flow; Output: `{predicted_class, attack_probability, "
                "anomaly_score, inference_ms}`.\n"
                "4. Technologies Used: scikit-learn `1.6.1`, XGBoost `3.5.0`, LightGBM `4.7.0`, CatBoost `1.2.10`, Optuna `5.1.0`, NumPy, Pandas, joblib artifact caching.\n"
                "5. Implementation Details: Exposes 5 explicit lifecycle states (`Trained`, `Loaded`, `Not Trained`, `Error`, `Unavailable`) "
                "with zero silent null coercion.\n"
                "6. Security Considerations: Retraining endpoints (`/api/admin/train`) require verified administrator session cookies."
            ),
        },
        {
            "id": "6.11",
            "title": "Module 10 — Explainable AI (SHAP-Aligned Attribution) Engine",
            "content": (
                "1. Purpose: Eliminate opaque 'black-box' blocks by generating audit-grade explanations for every risk verdict.\n"
                "2. Working Procedure: `explainable_ai.py` calculates additive feature attributions across 9 security dimensions "
                "(anomaly deviation, authentication age, device trust, geo drift, etc.) matching SHAP additive semantics [4], converting "
                "top contributors into concise plain-English statements.\n"
                "3. Input and Output: Input: Session/event telemetry vector; Output: Ranked feature weights + English explanation stored "
                "in `xai_decision_records`.\n"
                "4. Technologies Used: Python attribution module, JSONB/TEXT storage, `Asia/Kolkata` timestamp formatting.\n"
                "5. Implementation Details: Frontend `/dashboard/xai` formats both date and time (`24 Dec 2026, 08:30 PM IST`) and "
                "renders clean English cards without raw JSON `<pre>` blocks.\n"
                "6. Security Considerations: User XAI queries strictly filter by authenticated `user_id`."
            ),
        },
        {
            "id": "6.12",
            "title": "Module 11 — Hybrid Cloud Security Gateway & Policy Router (Scoped Simulation)",
            "content": (
                "1. Purpose: Model private-vs-public workload policy segmentation and log gateway routing evaluations cleanly.\n"
                "2. Working Procedure: `hybrid_cloud.py` maintains topology descriptors (`Private Core` vs `Public Cloud`) and processes "
                "simulated or API-driven gateway evaluations persisted to `gateway_requests` with explicit `is_simulation` flags.\n"
                "3. Input and Output: Input: Cloud node/zone evaluation payload; Output: Zone decision (`ALLOW`/`CHALLENGE`/`DENY`) + "
                "real DB metrics reconciliation.\n"
                "4. Technologies Used: FastAPI router `/api/cloud/*`, PostgreSQL `gateway_requests` & `cloud_configurations`.\n"
                "5. Implementation Details: Explicitly labels local gateway evaluations as policy simulations rather than live multi-VPC "
                "ingress proxies.\n"
                "6. Security Considerations: Enforces stricter minimum trust (70+) on Private Core workloads and blocks unauthenticated metrics access."
            ),
        },
        {
            "id": "6.13",
            "title": "Module 12 — Federated Learning Prototype (FedAvg Simulation)",
            "content": (
                "1. Purpose: Demonstrate collaborative multi-node model weight aggregation without pooling raw tenant datasets.\n"
                "2. Working Procedure: `federated_learning.py` splits tabular samples across 4 heterogeneous partitions (30%/28%/22%/20%), "
                "trains `RBFSampler` + `SGDClassifier(loss='log_loss')` locally on each node, and runs FedAvg coefficient averaging.\n"
                "3. Input and Output: Input: Federated training trigger; Output: Persisted `federated_rounds`, participants, global loss/accuracy.\n"
                "4. Technologies Used: scikit-learn linear/kernel approximators, PostgreSQL `federated_*` tables.\n"
                "5. Implementation Details: Exposes explicit metadata (`independent_cloud_deployment: False`, `differential_privacy_enabled: False`).\n"
                "6. Security Considerations: Restricts user queries to authorized participant context; admin routes govern round initiation."
            ),
        },
        {
            "id": "6.14",
            "title": "Module 13 — User Security Console & User Audit Activities",
            "content": (
                "1. Purpose: Empower operators with transparent session status, PIN management, and personal activity history.\n"
                "2. Working Procedure: Next.js routes (`/dashboard`, `/dashboard/audit`, `/dashboard/xai`, etc.) fetch user-scoped APIs "
                "and display the Security Profile modal (identity, email, registration timestamp, MFA & active device count).\n"
                "3. Input and Output: Input: Authenticated Bearer JWT; Output: Real PostgreSQL metrics, trust trends, and User Audit Activities.\n"
                "4. Technologies Used: Next.js App Router, Recharts, unified `formatAdminTimestamp` IST helper, null-safe formatters.\n"
                "5. Implementation Details: Strips admin-only internal records from User Audit Activities and renders collapsed View/Hide panels.\n"
                "6. Security Considerations: Never displays `.toFixed()` on nullable fields; blocks regular tokens from `/api/admin/*` (401/403)."
            ),
        },
        {
            "id": "6.15",
            "title": "Module 14 — Administrator SOC Portal, Threat Lab & PDF Reporting",
            "content": (
                "1. Purpose: Provide security administrators end-to-end observability, identity control, policy CRUD, and compliance exports.\n"
                "2. Working Procedure: Protected by constant-time `ADMIN_ACCESS_KEY` verification issuing signed `HttpOnly` admin cookies. "
                "Supports live search on Threat Feed & Active Sessions, safe confirmation dialogs for user/policy deletions, compact "
                "Threat Simulation execution (`/api/simulation/scenario`), AI & Dataset Intelligence, and PDF activity statements.\n"
                "3. Input and Output: Input: Admin session cookie + actions; Output: Live DB tables, IST-normalized logs, ReportLab PDFs.\n"
                "4. Technologies Used: Next.js BFF admin cookie proxy, FastAPI admin routes, ReportLab PDF builder.\n"
                "5. Implementation Details: Removed JSON statement downloads in favor of formatted English PDF statements without raw JSON.\n"
                "6. Security Considerations: Prevents privilege escalation, logs admin mutations to `audit_logs`, and invalidates sessions on logout."
            ),
        },
        {
            "id": "6.16",
            "title": "Module 15 — Media Inspection Prototype & Telemetry Provenance Guard",
            "content": (
                "1. Purpose: Provide safe file inspection while guaranteeing zero fabricated security image classifications or telemetry.\n"
                "2. Working Procedure: `image_classifier.py` validates uploaded images (`PNG`, `JPEG`, `JPG`, `WEBP` <= 10 MB) via Pillow "
                "within the 12 MB middleware body limit, extracting dimensions and Shannon entropy while explicitly reporting "
                "`Evaluation dataset unavailable` rather than guessing malicious labels.\n"
                "3. Input and Output: Input: Multipart image upload; Output: Metadata, entropy metric, and honest availability banner.\n"
                "4. Technologies Used: Pillow (`>=10.0.0`), Python math entropy, `DATA_PROVENANCE.md` governance contract.\n"
                "5. Implementation Details: Formalizes Class A (Neon DB records), Class B (CICIDS2017 benchmarks), and Class C (DOM telemetry).\n"
                "6. Security Considerations: Rejects spoofed oversized payloads and prohibits fabricating pixel-based threat verdicts."
            ),
        },
    ],
}

TABLES_CH4_TO_CH6 = {
    "table_4_1": {
        "caption": "Table 4.1: Minimum & Recommended Hardware Specifications",
        "headers": ["Component", "Minimum Specification", "Recommended Specification (500k ML + E2E)"],
        "rows": [
            ["Processor (CPU)", "Dual-Core x86_64 @ 2.2 GHz", "Quad-Core / Octa-Core Intel Core i5/i7 or Ryzen 5/7 @ >=3.0 GHz"],
            ["System Memory (RAM)", "8 GB DDR4", "16 GB DDR4 / DDR5 (supports pandas 500k flow pipeline cleanly)"],
            ["Storage Space", "10 GB free SSD space", "25 GB NVMe SSD (source, dataset, .next build & evidence artifacts)"],
            ["Network Connectivity", "Broadband internet for Neon Cloud / Auth", "Stable TLS HTTPS connectivity with DNS / DoH support"],
            ["Display & Client", "1280x720 Web Browser", "1920x1080 Modern Chromium / Firefox / Edge for SOC Dashboards"],
        ],
    },
    "table_4_2": {
        "caption": "Table 4.2: Verified Software Stack & Exact Dependency Versions",
        "headers": ["Layer / Component", "Technology / Package", "Verified Version", "Role in System"],
        "rows": [
            ["Frontend Framework", "Next.js / React / TypeScript", "14.2.35 / 18.2 / 5.3.3", "37 App Router pages, SSR & Same-Origin BFF proxy"],
            ["UI Styling & Charts", "Tailwind CSS / Recharts / Zustand", "3.3.6 / 2.10.3 / 4.4.1", "Dark SOC theme, real-time telemetry charts & store"],
            ["Backend API Server", "FastAPI / Uvicorn / Pydantic", "0.115.6 / 0.34.0 / 2.10.5", "112 async REST routes, schema validation & OpenAPI"],
            ["Auth & Cryptography", "PyJWT / Passlib / bcrypt / cryptography", "2.8.0 / 1.7.4 / 4.0.1 / >=43", "JWT signing/JWKS, password & 6-digit PIN hashing"],
            ["Database Drivers", "psycopg + pool / aiosqlite", "3.2.3 / 3.2.6 / >=0.20.0", "Neon Cloud PostgreSQL primary + local SQLite fallback"],
            ["AI & Data Stack", "scikit-learn / XGBoost / LightGBM / CatBoost / Optuna", "1.6.1 / 3.5.0 / 4.7.0 / 1.2.10 / 5.1.0", "82-feature Soft-Voting Ensemble, HistGB, RF, Isolation Forest"],
            ["PDF & Media Utils", "ReportLab / Pillow / HTTPX", ">=4.0.0 / >=10.0.0 / >=0.28.1", "PDF activity statements, image entropy, Neon Auth calls"],
            ["QA & Testing", "pytest / Playwright / Chrome", ">=8.3.4 / ^1.59.1", "Automated backend unit/security & Chromium browser E2E"],
        ],
    },
    "table_4_3": {
        "caption": "Table 4.3: Core Functional Requirements Specification",
        "headers": ["Req ID", "Module / Feature", "Functional Specification"],
        "rows": [
            ["FR-01", "Strong Registration", "Enforce 5-rule strong password validation & email verification before activation."],
            ["FR-02", "Two-Stage MFA Login", "Authenticate email/password followed by mandatory user-defined 6-digit Secure PIN."],
            ["FR-03", "Self-Service Recovery", "Support Neon Auth OTP-based Forgot Password and Secure PIN Reset without external SMTP."],
            ["FR-04", "Continuous Auth", "Collect asynchronous DOM behavior telemetry and update session Trust/Risk scores dynamically."],
            ["FR-05", "Inactivity Lock", "Transition idle/anomalous sessions to HTTP 423 Locked and require PIN unlock to resume."],
            ["FR-06", "AI & XAI Engine", "Classify flows via 17-class CICIDS2017 model + Isolation Forest with plain-English XAI reasons."],
            ["FR-07", "SOC Admin Portal", "Manage users, security policies CRUD, live threat feed search, simulations & PDF audit reports."],
        ],
    },
    "table_4_4": {
        "caption": "Table 4.4: Core Non-Functional & Security Requirements Specification",
        "headers": ["Attr ID", "Quality Attribute", "Verified Guarantee / Implementation Target"],
        "rows": [
            ["NFR-01", "Role & Data Isolation", "Strict RBAC separation blocking operator JWTs from `/api/admin/*` (401/403) & scoping user logs."],
            ["NFR-02", "Replay & CSRF Guard", "Single-use atomic MFA/reset tokens, JTI revocation tracking, & Origin/Referer enforcement."],
            ["NFR-03", "Inference Speed", "Sub-millisecond per-flow classification (0.2651 ms Soft-Voting test batch latency)."],
            ["NFR-04", "Audit Timezone Uniformity", "UTC database persistence formatted consistently to `Asia/Kolkata` (IST) across portal & PDFs."],
            ["NFR-05", "Reliability & Fallback", "Automatic DoH DNS resolution fallback and seamless SQLite initialization if Postgres fails."],
            ["NFR-06", "Zero-Null UI Safety", "Defensive numeric guards preventing runtime `toFixed()` crashes across dashboards."],
        ],
    },
    "table_5_1": {
        "caption": "Table 5.1: Primary PostgreSQL / SQLite Database Tables & Key Relationships",
        "headers": ["Table Name", "Primary Key / FKs", "Core Tracked Fields & Purpose"],
        "rows": [
            ["users", "PK: id (UUID)", "Email, bcrypt password_hash & pin_hash, role, email_verified, secure_pin_configured."],
            ["user_sessions", "PK: id; FK: user_id", "Trust_score, risk_score, session_status (ACTIVE/LOCKED/REVOKED), inactivity_threshold, IP."],
            ["mfa_challenges", "PK: id; FK: user_id", "Challenge_type, expires_at, attempt_count, max_attempts, consumed_at atomic lock."],
            ["pin_reset_tokens", "PK: id; FK: user_id", "Hashed reset token, purpose, verified_at, expires_at, single-use used_at timestamp."],
            ["trust_policies / rules", "PK: id", "Zero Trust policy name, priority, min_trust, max_risk, enforcement action, JSON conditions."],
            ["xai_decision_records", "PK: id; FK: user_id", "Model_version, risk_score, feature attributions, plain-English decision explanation, created_at."],
            ["audit_logs", "PK: id; FK: user_id", "Immutable security & auth activity type, status, IP, English details, is_simulation, UTC time."],
            ["gateway_requests", "PK: id; FK: user_id", "Hybrid cloud gateway tier, evaluated risk/trust, policy verdict, is_simulation marker."],
            ["federated_rounds / models", "PK: round_id", "Participant allocation, local/global accuracy, round status, non-DP prototype flags."],
        ],
    },
    "table_6_1": {
        "caption": "Table 6.1: Overview of the 15 Verified Architectural & Functional Modules",
        "headers": ["Mod #", "Module Name", "Primary File(s)", "Auth Scope"],
        "rows": [
            ["M01", "Registration & Password Rules", "backend/main.py, security.py, register/page.tsx", "Public"],
            ["M02", "Neon Auth Integration & OTP", "backend/neon_network.py, frontend/app/api/*", "Managed IdP"],
            ["M03", "Two-Stage Login MFA", "backend/main.py, login/page.tsx", "Public -> MFA"],
            ["M04", "Secure PIN Setup & Reset", "backend/main.py, setup-secure-pin, reset-secure-pin", "Challenge / HttpOnly Cookie"],
            ["M05", "Forgot Password Flow", "backend/main.py, forgot-password, reset-password", "OTP Verified"],
            ["M06", "Continuous Behavioral Auth", "behaviorTracker.ts, continuous_auth.py", "Authenticated"],
            ["M07", "HTTP 423 Inactivity Lock", "backend/main.py, security.py, SessionLockModal.tsx", "Authenticated"],
            ["M08", "Zero Trust Policy Engine", "backend/main.py, zero_trust_policy.py, trust_risk_engine.py", "PDP / Admin CRUD"],
            ["M09", "ML Anomaly & CICIDS Classifier", "backend/ml_dataset_pipeline.py, ml_model_training.py, models/*", "Auth / Admin Train"],
            ["M10", "Explainable AI (SHAP-Aligned)", "backend/explainable_ai.py, dashboard/xai/page.tsx", "User / Admin"],
            ["M11", "Hybrid Cloud Gateway (Scoped)", "backend/hybrid_cloud.py, frontend/app/cloud", "Auth / Admin"],
            ["M12", "Federated Learning Prototype", "backend/federated_learning.py, admin/federated-learning", "Auth / Admin"],
            ["M13", "User Console & Audit Activities", "dashboard/page.tsx, dashboard/audit/page.tsx", "User Scoped"],
            ["M14", "Admin SOC Portal & PDF Reports", "admin/*/page.tsx, pdf_report.py, main.py", "Admin HttpOnly Cookie"],
            ["M15", "Media Check & Data Provenance", "image_classifier.py, DATA_PROVENANCE.md", "Admin / Global"],
        ],
    },
}
