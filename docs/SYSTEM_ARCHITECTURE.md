# System Architecture

## 1. NIST SP 800-207 Aligned Four-Tier Architecture

The platform separates identity enforcement, risk inference, and persistent storage across four decoupled tiers:

![Four-Tier System Architecture](diagrams/diag_1_overall_architecture.png)

### Tier 1 — Presentation & Continuous Telemetry Client (`frontend/`)
- Built with **Next.js 14 App Router** spanning **37 page routes** across public landing (`/`), user authentication (`/auth/*`, `/login`, `/verify-email`, `/setup-secure-pin`, `/forgot-secure-pin`, `/reset-secure-pin`), user security dashboards (`/dashboard/*`, `/policies/*`, `/security/*`, `/cloud`, `/federated`, `/research/dashboard`), and administrator Security Operations pages (`/admin/*`).
- **`behaviorTracker.ts` / Continuous Telemetry Collector:** Tracks keystroke timing cadence, mouse pointer distance and speed, click counts, scroll bursts, and idle duration in milliseconds — never recording raw keystroke characters or PII content.
- **Session Lock Overlay (`SessionLockOverlay.tsx`):** Automatically intercepts API HTTP `423 Locked` responses and renders a modal requiring the user's 6-digit Secure PIN to restore the session server-side.

### Tier 2 — Policy Enforcement Point & Same-Origin BFF (`frontend/app/api/`, `backend/main.py`, `backend/security.py`)
- **Next.js BFF Route Handlers:** Proxy admin login/logout (`/api/admin/login`, `/api/admin/logout`) and Neon Auth endpoints (`/api/neon-auth/[...path]`) over same-origin `HttpOnly` cookies so bearer tokens and upstream auth secrets remain hidden from browser scripts.
- **FastAPI Middleware Stack (`backend/main.py`):**
  1. `CORSMiddleware` restricted to explicitly allowlisted local/configured origins (never wildcard `*` with credentials).
  2. Request payload cap middleware blocking requests exceeding `12 MB` (`HTTP 413`).
  3. Security header injector adding `Content-Security-Policy`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, and `Strict-Transport-Security`.
  4. Origin / Referer CSRF validator on state-changing routes authenticating via `HttpOnly` cookies.
  5. SQL-backed sliding/fixed window rate limiter (`backend/rate_limiter.py` -> `rate_limit_buckets`).
  6. Unified session & revocation guard verifying JWT signatures, JTI presence in `revoked_tokens`, `user_sessions.session_status`, and admin `admin_sessions`.

### Tier 3 — Policy Decision Point, Dual-Stream AI & Research Prototypes (`backend/`)
- **Trust & Risk Engine (`backend/trust_risk_engine.py`):** Computes real-time quantitative Trust Score ($T \in [0,100]$), Risk Score ($R \in [0,100]$), Decision Confidence, and risk severity bands.
- **AI Risk Stream 1 — Behavioral Drift (`backend/ml_model_training.py` / `continuous_auth.py`):** Loads 120-tree `IsolationForest` (`backend/models/isolation_forest.joblib`) for real-time continuous anomaly detection with deterministic fail-secure degradation (`risk_score=85.0`) if missing.
- **AI Risk Stream 2 — 17-Class Network IDS (`backend/ml_dataset_pipeline.py`, `ml_model_training.py`):** Loads `feature_pipeline.joblib` (82 clean + kinematic features) and `best_model.joblib` (Optuna-tuned XGBoost + LightGBM + CatBoost Soft-Voting Ensemble) for 17-class flow attribution and binary Benign-vs-Attack scoring.
- **Explainable AI (`backend/explainable_ai.py`):** Computes per-dimension feature contributions and plain-English natural language justifications persisted in `xai_decision_records`.

### Tier 4 — Dual-Engine Persistence & Managed Identity (`backend/database.py`, `backend/neon_network.py`)
- **Primary Database:** Neon Cloud PostgreSQL accessed asynchronously via `psycopg3` + `AsyncConnectionPool`.
- **DNS Resilience (`backend/neon_network.py`):** Translates OS `socket.getaddrinfo` failures into HTTPS queries against Cloudflare (`1.1.1.1`) and Google (`8.8.8.8`, `dns.google`) RFC 8484 DoH resolvers while preserving original hostname TLS SNI and SSL certificate verification (`sslmode=require`).
- **Automatic Local Fallback:** Seamlessly initializes local SQLite (`backend/zero_trust.db`) via `aiosqlite` with statement-by-statement DDL execution and dialect-normalized SQL translation (`$1`/`%s` <-> `?`, `TIMESTAMPTZ` <-> `TEXT`).

---

## 2. Scoped Hybrid-Cloud Zone Segmentation Topology

![Hybrid-Cloud Segmentation Architecture](diagrams/diag_7_hybrid_cloud_architecture.png)

In software verification (`HybridCloudService`, `backend/hybrid_cloud.py`), resource access requests are classified into two conceptual security zones enforced by the FastAPI PDP:
- **Tier 1 Private Core Zones:** Auth service, employee database, sensitive vaults (strict policy threshold: `DENY >= 80`, `CHALLENGE >= 40`).
- **Tier 3 Public Cloud Zones:** Public APIs, analytics services, object storage buckets (standard policy threshold: `DENY >= 80`, `CHALLENGE >= 60`).
- **Engineering Boundary:** All zone gateway transitions and Admin Threat Simulations execute in-process inside the local FastAPI PEP/PDP and record `is_simulation = TRUE` inside `gateway_requests`. Live AWS/GCP VPC peering or Kubernetes Envoy `ext_authz` sidecars are designated future deployment extensions.
