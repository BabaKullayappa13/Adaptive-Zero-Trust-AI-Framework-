# Project Directory Structure & Operational Runbook

> **Synchronized with Verified Codebase & Phase II Upgrade.** For deep technical documentation, see [README.md](README.md) and the structured guides under [`docs/`](docs/).

## Repository Layout

```text
Adaptive-Zero-Trust-AI-Framework--main/
├── backend/                              # FastAPI 0.115.6 Policy Enforcement Point & PDP
│   ├── models/                           # Serialized ML models, pipelines & research plots
│   │   ├── best_model.joblib             # Phase II Winner: XGBoost + LightGBM + CatBoost Soft-Voting
│   │   ├── feature_pipeline.joblib       # 82 clean + kinematic feature preprocessor
│   │   ├── isolation_forest.joblib       # 120-tree continuous behavioral drift detector
│   │   ├── federated_global_model.joblib # 4-node local FedAvg prototype artifact
│   │   ├── evaluation_results.json       # Verified dual-phase benchmark & CV metrics
│   │   └── research_plots/               # Training & ROC/CM benchmark visualizations
│   ├── main.py                           # FastAPI entrypoint, security middleware & REST endpoints
│   ├── database.py                       # Neon PostgreSQL (psycopg3 pool) + SQLite fallback (34 tables)
│   ├── neon_network.py                   # Cloudflare/Google RFC 8484 DoH fallback & Neon health probes
│   ├── security.py                       # JWT/JWKS verification, bcrypt, HTTP 423 session lock guard
│   ├── trust_risk_engine.py              # Quantitative CARTA Trust & Risk scoring equations
│   ├── zero_trust_policy.py              # DB policy loader & rule matcher
│   ├── security_pipeline.py              # ALLOW / CHALLENGE / DENY orchestration
│   ├── continuous_auth.py                # 9-feature DOM behavioral orchestrator
│   ├── explainable_ai.py                 # SHAP-aligned 9-factor attributions & plain-English XAI
│   ├── ml_dataset_pipeline.py            # CICIDS2017 Unified loader, audit & 82-feature engineering
│   ├── ml_base_paper_models.py           # Phase I (HistGB/RF/SVM + RFE-15) baseline evaluator
│   ├── ml_model_training.py              # Phase II Optuna 7-model trainer & soft-voting selector
│   ├── federated_learning.py             # Local 4-partition RBFSampler + SGDClassifier FedAvg prototype
│   ├── hybrid_cloud.py                   # Scoped local zone router (is_simulation=true)
│   ├── image_classifier.py               # Media upload Pillow/entropy check (dataset unconfigured)
│   ├── pdf_report.py                     # Plain-English IST User Activity PDF generator
│   └── zero_trust.db                     # Local SQLite fallback database
│
├── frontend/                             # Next.js 14 (^14.0.0) TypeScript App Router (37 page routes)
│   ├── app/                              # Public, Auth, User Dashboard (/dashboard/*), Admin SOC (/admin/*)
│   │   └── api/                          # Same-origin BFF proxies (/api/admin/*, /api/neon-auth/[...path])
│   ├── components/                       # UI cards, charts, SessionLockOverlay, threat panels
│   └── lib/                              # API fetchers, behaviorTracker.ts, IST date formatters
│
├── data/
│   ├── raw/CICIDS2017/CICIDS2017.csv     # 500,000 cleaned 17-class flows (270.47 MB)
│   └── processed/                        # Leak-free stratified train (350k), val (75k), test (75k)
│
├── tests/                                # 13 pytest suites (security, auth, ML, DB, gateway, federated)
├── docs/                                 # 12 modular technical documentation files + diagrams/
├── IEEE_Research_Paper/                  # Two-column IEEE Paper (MD, DOCX, PDF), results/ & verification
└── Project_Report_Output/                # Preserved 83-page B.Tech Major Project Report (Phase I)
```

---

## Runbook Commands

```powershell
# Start Backend API (http://127.0.0.1:8000)
cd backend
..\backend\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000

# Start Frontend UI (http://127.0.0.1:3000)
cd frontend
npm run dev

# Run Automated Tests
backend\.venv\Scripts\python.exe -m pytest tests/ -q

# Production Frontend Build Check
npm --prefix frontend run build
```
