# Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security

An enterprise-oriented, NIST SP 800-207 and Gartner CARTA-aligned full-stack security framework combining **continuous behavioral authentication**, **AI/ML intrusion detection**, **adaptive 6-digit Secure PIN & Neon Auth OTP identity verification**, and **server-enforced HTTP 423 session locking**.

> **Major Project Report & Research Outputs:**  
> The preserved 83-page major project report ([Adaptive_Zero_Trust_AI_Project_Report.pdf](Project_Report_Output/Adaptive_Zero_Trust_AI_Project_Report.pdf), Phase I Baseline) and the dual-phase IEEE Conference paper ([IEEE_Research_Paper.md](IEEE_Research_Paper/IEEE_Research_Paper.md) | [PDF](IEEE_Research_Paper/IEEE_Research_Paper.pdf) | [DOCX](IEEE_Research_Paper/IEEE_Research_Paper.docx)) jointly document both the Phase I baseline (`92.36%` 17-class HistGradientBoosting) and Phase II Optuna upgrade (`96.72%` 17-class XGBoost + LightGBM + CatBoost Soft-Voting Ensemble).

---

## Core Architecture Overview

![Overall System Architecture](docs/diagrams/diag_1_overall_architecture.png)

1. **Tier 1 — Presentation & Continuous Agent (`frontend/`):** Next.js 14 (`^14.0.0`) App Router across **37 page routes** plus client-side `behaviorTracker.ts` collecting anonymized mouse kinematics, keystroke intervals, click/scroll rates, and idle duration without logging keystroke text.
2. **Tier 2 — Same-Origin BFF & FastAPI PEP (`frontend/app/api/`, `backend/main.py`, `backend/security.py`):** CORS allowlist enforcement, CSP/HSTS/X-Frame-Options security headers, Origin/Referer CSRF verification on cookie-mutating endpoints, 12 MB request size limit, SQL-backed rate limiting (`rate_limit_buckets`), `HttpOnly` signed session cookies, and dual JWT/JWKS validation (`HS256` local + `RS256/EdDSA` Neon JWKS).
3. **Tier 3 — Policy Decision Point & AI Engines (`backend/`):**
   - **Behavioral Anomaly Stream:** 120-tree `IsolationForest` (`contamination=0.1`) over 9 session features, failing secure at `risk_score=85.0` if artifacts are unavailable.
   - **17-Class Network Threat Classifier:** Dual-phase benchmarked CICIDS2017 Unified pipeline (`ml_dataset_pipeline.py`, `ml_base_paper_models.py`, `ml_model_training.py`) serving `best_model.joblib` via FastAPI.
   - **Zero Trust Policy & XAI Engine:** Continuous `calculate_trust_score` / `calculate_risk_score` equations (`trust_risk_engine.py`), zone-aware `ALLOW` / `CHALLENGE` / `DENY` enforcement (`zero_trust_policy.py`, `security_pipeline.py`), and SHAP-aligned plain-English XAI persistence (`explainable_ai.py`).
   - **Scoped Local Research Prototypes (Clearly Tagged):** `HybridCloudService` (`is_simulation=true` Tier 1 Private vs. Tier 3 Public zone routing), Admin Threat Simulations (`is_simulation=true`), `FederatedLearningService` (4-partition local `RBFSampler` + `SGDClassifier` FedAvg), and `ImageClassifierService` (metadata/entropy upload validator; evaluation dataset unconfigured).
4. **Tier 4 — Persistence & Identity Stores (`backend/database.py`, `backend/neon_network.py`):** Neon Cloud PostgreSQL (`psycopg3` connection pool + RFC 8484 Cloudflare/Google DoH DNS fallback) with automatic local SQLite fallback (`backend/zero_trust.db`) across **34 relational tables**.

---

## Verified Dual-Phase AI/ML Benchmark Summary

All experiments run on identical leak-free stratified splits of `data/raw/CICIDS2017/CICIDS2017.csv` (`500,000` flows, `17` classes: `BENIGN` + `12` UNB CICIDS2017 attacks + `4` Extended-2026 variants, `0` duplicates, `0` conflicting labels; `350,000` Train / `75,000` Val / `75,000` untouched Test):

| Phase | Winning Model | Feature Pipeline | 17-Class Test Acc | Macro F1 | Binary Attack Acc | FP / FN (75k Test) | Batch Latency |
|---|---|---|---|---|---|---|---|
| **Phase I (Report1 Baseline)** | `HistGradientBoosting` | `StandardScaler` + `PCA(10)` + `RFE(15)` | **92.36%** | **88.90%** | **99.97%** | 20 / 0 | 0.1360 ms/flow |
| **Phase II (Codebase Optuna)** | `XGBoost + LightGBM + CatBoost` Soft-Voting | 70 Non-Zero Base + 12 Kinematic Ratios (`82` feats) | **96.72%** | **95.42%** | **100.00%** | **0 / 0** | 0.2651 ms/flow |

---

## Quick Start

```powershell
# 1. Backend API (http://127.0.0.1:8000)
cd backend
..\backend\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000

# 2. Frontend UI (http://127.0.0.1:3000)
cd frontend
npm run dev
```

For full environment configuration, Neon Auth setup, and deployment notes, see [docs/INSTALLATION_AND_SETUP.md](docs/INSTALLATION_AND_SETUP.md).

---

## Documentation Directory

| Document | Focus & Scope |
|---|---|
| [Project Overview](docs/PROJECT_OVERVIEW.md) | Problem statement, dual-phase objectives, technology stack, and feature maturity matrix |
| [System Architecture](docs/SYSTEM_ARCHITECTURE.md) | 4-tier PEP/PDP architecture, hybrid-cloud zone segmentation, BFF & DoH design |
| [Methodology](docs/METHODOLOGY.md) | Continuous adaptive authentication lifecycle, Lock/Unlock state machine, PIN/Password workflows |
| [AI & ML Documentation](docs/AI_ML_DOCUMENTATION.md) | Dual-phase CICIDS2017 benchmark, Isolation Forest, Optuna tuning, SHAP-aligned XAI, CV/Port-Shift audits |
| [Dataset Documentation](docs/DATASET_DOCUMENTATION.md) | 500,000-flow CICIDS2017 Unified provenance, 17-class counts, SHA-256 verification, quality audits |
| [Authentication Documentation](docs/AUTHENTICATION_DOCUMENTATION.md) | Strong passwords, two-stage MFA, Neon Auth Sign-In OTP PIN reset, JTI session revocation |
| [Zero Trust Security](docs/ZERO_TRUST_SECURITY.md) | Exact Trust/Risk formulas, `ALLOW`/`CHALLENGE`/`DENY` gates, CSRF/RBAC/Rate-Limit controls |
| [API Documentation](docs/API_DOCUMENTATION.md) | Complete FastAPI & Next.js BFF endpoint inventory grouped by access level and tag |
| [Database Documentation](docs/DATABASE_DOCUMENTATION.md) | Dual-engine PostgreSQL/SQLite abstraction and all 35 relational tables |
| [Testing & Validation](docs/TESTING_AND_VALIDATION.md) | Pytest security/ML suites, Next.js build verification, Playwright E2E checks, and live API contracts |
| [Installation & Setup](docs/INSTALLATION_AND_SETUP.md) | Prerequisites, virtual environment, `.env` placeholders, database initialization, and run commands |
| [Limitations & Future Work](docs/LIMITATIONS_AND_FUTURE_WORK.md) | Explicit engineering boundaries, simulation scopes, dataset gaps, and roadmap |
| [IEEE Research Paper](IEEE_Research_Paper/IEEE_Research_Paper.md) | Complete two-column IEEE paper (`MD` / `DOCX` / `PDF`), diagrams, and [Verification Summary](IEEE_Research_Paper/VERIFICATION_SUMMARY.md) |
