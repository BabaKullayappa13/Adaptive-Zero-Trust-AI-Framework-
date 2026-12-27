"""
Academic Chapters 7, 8, 9, and 10 + Appendices for the B.Tech Major Project Report:
Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security.
Updated for verified Phase I Baseline + Phase II Optuna 82-Feature Soft-Voting Results.
"""

CHAPTER_7 = {
    "title": "CHAPTER 7: DATASET AND MACHINE LEARNING",
    "sections": [
        {
            "id": "7.1",
            "title": "Dataset Provenance & Integrity Verification (CICIDS2017 Unified)",
            "content": (
                "The supervised intrusion detection pipeline is trained and audited against `CICIDS2017 (Cleaned / Unified "
                "Multi-Class Dataset)` stored at `data/raw/CICIDS2017/CICIDS2017.csv` (270,472,961 bytes; SHA-256 checksum "
                "`0e1a2240c7ed8f41ee6afaafb5239031cc26db7c27f6c7412ece1e8b44312800`; validated `2026-12-25T07:49:15+00:00`). "
                "Automated integrity checks confirm exactly 500,000 network flow records across 79 columns (78 numeric flow "
                "statistics + `Label`), with 0 missing values, 0 infinite entries, 0 exact duplicate rows, and 0 conflicting "
                "feature-identical labels.\n\n"
                "In the interest of academic rigor, Table 7.1 and Figure 7.1 explicitly separate `BENIGN` (261,278 flows, 52.26%) "
                "and the 12 original UNB CICIDS2017 attack categories (92,286 flows, 18.46%) from 4 extended modern threat categories "
                "integrated into the unified dataset (`DDoS-HTTP3-RapidReset-2026`, `Infiltration-AI-StealthC2-2026`, "
                "`DDoS-Adaptive-AI-2026`, and `WebAttack-AI-PromptInjection-2026`, totaling 146,436 flows, 29.29%). Max class "
                "imbalance ratio between `BENIGN` and `Heartbleed` (3,001) is 87.06 : 1."
            ),
            "table_ref": "table_7_1",
            "figure_ref": "fig_7_1_dataset_class_distribution.png",
        },
        {
            "id": "7.2",
            "title": "Leak-Free Preprocessing, 82-Feature Engineering & Cross-Validation Audits",
            "content": (
                "To prevent data leakage and guarantee unbiased generalization, the 500,000 flows are stratified across all 17 "
                "classes into three disjoint partitions (`random_state=42`): 350,000 training flows (70%), 75,000 validation flows "
                "(15%), and 75,000 untouched test flows (15%), verified to share 0 duplicate MD5 feature hashes across splits.\n\n"
                "In Phase I (Baseline), `SimpleImputer(strategy='median')`, `StandardScaler`, 10-component PCA (70.03% variance), "
                "and Recursive Feature Elimination (`RFE-15`) compressed flows down to 15 predictors (`HistGradientBoosting` 92.36%). "
                "In Phase II (Optimization), `ml_dataset_pipeline.py` retains all 70 non-zero-variance CICFlowMeter attributes "
                "(dropping 8 constant zero-variance columns such as `Bwd PSH Flags` and bulk averages) and engineers 12 "
                "deterministic row-wise kinematic flow ratios (`Eng_Fwd_Bwd_Byte_Ratio`, `Eng_PSH_Per_Pkt`, `Eng_SYN_ACK_Ratio`, "
                "`Eng_Pkt_Len_CV`, `Eng_Init_Win_Ratio`, `Eng_Active_Idle_Ratio`, etc.) for a total of 82 features.\n\n"
                "Table 7.4 and Figure 7.4 rank the top 15 predictors (`RST Flag Count` 0.2107, `CWE Flag Count` 0.1473, `Fwd URG "
                "Flags` 0.1213, `ECE Flag Count` 0.0923, `min_seg_size_forward` 0.0776, `Eng_PSH_Per_Pkt` 0.0342). Destination Port "
                "ablation on a 120k->75k validation slice scored 95.99% without `Destination Port` vs. 95.97% with it, confirming "
                "kinematic reliance. Three-fold CV on training data recorded 95.68% (+/- 0.05%) Stratified, 95.67% (+/- 0.13%) "
                "In-Fold SMOTE, and 82.83% (+/- 13.13%, Macro F1 39.37%) under strict Port-Bucket `GroupKFold`."
            ),
            "table_ref": "table_7_4",
            "figure_ref": "fig_7_4_rfe_feature_importance.png",
        },
        {
            "id": "7.3",
            "title": "Dual-Phase Multi-Classifier & Optuna Ensemble Benchmark Results",
            "content": (
                "All models were trained on the identical 350,000-flow training split (`evaluation_results.json`, timestamp "
                "`2026-12-26T13:15:48+00:00`), with Optuna TPE hyperparameter optimization executed strictly over a 45k->25k "
                "training/validation sub-slice (`optuna_cv_results.json`), best-model selection performed solely on `val.csv` "
                "(75,000 flows), and `test.csv` (75,000 flows) evaluated once:\n"
                "- Phase I Baseline (15 RFE Features): `HistGradientBoosting` achieved 92.36% test accuracy (88.90% macro F1); "
                "`Random Forest` reached 92.53%; `Linear SVM` achieved 49.92%.\n"
                "- Phase II Optuna Suite (82 Clean + Kinematic Features): All 7 models exceeded 95% 17-class test accuracy: "
                "`Random Forest` (95.27%), `CatBoost` (95.79%), `HistGradientBoosting` (96.53%), `XGBoost` (96.57%), `XGBoost + "
                "Random Forest` (96.58%), `LightGBM` (96.72%, val 96.61%), and the validation-winning **XGBoost + LightGBM + "
                "CatBoost Soft-Voting Ensemble** (train 99.98%, val **96.67%**, test **96.72%**, weighted F1 **96.70%**, macro F1 "
                "**95.42%**, OvR ROC-AUC **0.9991**).\n\n"
                "Table 7.2 and Figure 7.2 summarize both Phase I baseline and Phase II ensemble results."
            ),
            "table_ref": "table_7_2",
            "figure_ref": "fig_7_2_model_benchmark_comparison.png",
        },
        {
            "id": "7.4",
            "title": "Binary Attack-vs-Benign Confusion Matrix & Per-Class Progression",
            "content": (
                "Collapsing 17 classes into operational threat screening (Attack vs. `BENIGN`) across the 75,000 untouched test "
                "flows demonstrates complete benign separation in Phase II (Table 7.3 & Figure 7.3): the **XGBoost + LightGBM + "
                "CatBoost Soft-Voting Ensemble**, `LightGBM`, `XGBoost`, and `XGBoost + Random Forest` all achieved **100.00% "
                "binary detection accuracy** (`TP = 35,808`, `TN = 39,192`, `FP = 0`, `FN = 0`), eliminating the 20 benign false "
                "positives seen in Phase I (`99.97%`).\n\n"
                "Restoring full 82-feature TCP flags and kinematic ratios produced major gains across the hardest web and extended "
                "2026 threat classes compared to Phase I: `DDoS-Adaptive-AI-2026` rose from 56.88% to **84.11% F1**, "
                "`WebAttack-AI-PromptInjection-2026` from 40.44% to **67.93% F1**, `Web Attack - Brute Force` from 73.50% to "
                "**91.91% F1**, and `Web Attack - XSS` from 73.70% to **91.59% F1**, while 11 original CICIDS2017 categories exceed "
                "99.8% F1 (`BENIGN`, `Heartbleed`, `Infiltration`, `Web Attack - Sql Injection` at **100.00%**)."
            ),
            "table_ref": "table_7_3",
            "figure_ref": "fig_7_3_confusion_matrix.png",
        },
        {
            "id": "7.5",
            "title": "Base Paper Benchmark Comparison & Inference Latency",
            "content": (
                "Figure 7.5 juxtaposes the Phase II Soft-Voting Ensemble against published base-paper (~92.4% accuracy, 84.1% "
                "recall, 6.8% FPR, ~85 ms latency), IEEE IDS baseline (92.0%), and Phase I `HistGradientBoosting` (92.36%). The "
                "Phase II winner achieves **96.72% accuracy** (+4.32 pts vs. base paper), **96.72% weighted recall** (+12.62 pts), "
                "**0.00% benign FPR** (-6.80 pts), **96.70% weighted F1** (+8.50 pts), **0.9991 ROC-AUC**, and **0.2651 ms/flow** "
                "test batch inference latency (with individual `CatBoost` running at `0.0069 ms/flow`)."
            ),
            "figure_ref": "fig_7_5_base_paper_and_latency.png",
        },
        {
            "id": "7.6",
            "title": "Behavioral Isolation Forest, SHAP-Aligned XAI & 5-State Governance",
            "content": (
                "Complementing supervised network flow classification, an unsupervised `IsolationForest` (`n_estimators=120`) "
                "evaluates runtime user behavior deviations across keystroke, mouse velocity, idle ratio, device change, and "
                "IP geolocation shifts (failing secure at `risk_score=85.0` on any missing artifact). Feature contributions pass "
                "through `explainable_ai.py` to generate additive attributions stored alongside plain-English explanations.\n\n"
                "Additionally, Table 7.5 defines the 5 explicit ML lifecycle status states (`Trained`, `Loaded`, `Not Trained`, "
                "`Error`, `Unavailable`) surfaced in `/api/admin/ai-monitoring/overview` and `/admin/xai` to eliminate fragile "
                "null-metric UI crashes."
            ),
            "table_ref": "table_7_5",
        },
    ],
}

CHAPTER_8 = {
    "title": "CHAPTER 8: TESTING AND RESULTS",
    "sections": [
        {
            "id": "8.1",
            "title": "Testing Strategy & Security Hardening Verification (M1-M10)",
            "content": (
                "Multi-layer validation combined backend pytest suites (unit, authentication, authorization, ML pipeline, "
                "rate limiting, and database fallback), TypeScript/Next.js production compilation, FastAPI live Swagger validation, "
                "and Playwright Chromium end-to-end execution against real Neon Cloud PostgreSQL storage. Table 8.1 catalogs all "
                "verified security hardening controls implemented across the framework."
            ),
            "table_ref": "table_8_1",
        },
        {
            "id": "8.2",
            "title": "Automated Build, Pytest & Playwright Chromium E2E Summary",
            "content": (
                "Table 8.2 presents exact measured verification results observed directly in workspace executions:\n"
                "- Next.js Production Build (`npm --prefix frontend run build`): All 41/41 App Router routes compiled cleanly "
                "without TypeScript errors after the final dashboard and ML updates.\n"
                "- Phase II ML, Policy & Gateway Pytest Suite (`pytest tests/test_ml_pipeline.py "
                "tests/test_gateway_and_ai_monitoring.py tests/test_zero_trust_policy.py`): Passed **11/11** assertions.\n"
                "- Full Offline-Sandboxed Backend 86-Test Pytest Suite (`pytest tests/ -q`): Executed all 13 test files in "
                "160.96s with **83 passed and 3 failed**, where all 3 failures were exclusively `[LIVE NEON]` external network "
                "DNS checks (`test_live_neon_auth_dns_and_ok`, `test_live_neon_jwks_reachable`, "
                "`test_live_neon_auth_password_reset_otp_endpoints`) blocked inside the offline sandbox.\n"
                "- Live FastAPI Contract Verification: `GET /api/admin/ai-monitoring/overview`, `/api/research/metrics/latest`, "
                "`/api/research/dashboard/summary`, and `/api/research/baseline-comparison/report` all returned HTTP 200 OK "
                "serving Phase II Soft-Voting (`96.72%`) artifacts.\n"
                "- Playwright Chromium End-to-End Suite (`testing/e2e/run_e2e_suite.py`): Executed 12 end-to-end specs in "
                "4.8 minutes with zero uncaught page errors or HTTP 500 server failures during live online UI verification."
            ),
            "table_ref": "table_8_2",
        },
        {
            "id": "8.3",
            "title": "Public Entry, Strong Registration & Login UI Verification",
            "content": (
                "Figures 8.1 through 8.4 verify public onboarding, real-time 5-rule strong-password enforcement with confirmation "
                "matching, unified Sign In / Get Started styling, visible Forgot Password? controls, and Neon Auth Email OTP "
                "password recovery."
            ),
            "figure_refs": ["landing_page.png", "register_page.png", "login_page.png", "forgot_password_otp.png"],
        },
        {
            "id": "8.4",
            "title": "Secure PIN Enrollment, Reset & Continuous Operator Console Verification",
            "content": (
                "Figures 8.5 through 8.11 confirm blank-by-default 6-digit Secure PIN setup, Neon Auth OTP self-service PIN "
                "reset completion, populated operator command center KPIs (zero skeleton artifacts), User Security Profile modal, "
                "continuous behavioral monitoring console, HTTP 423 Session Inactive & Locked overlay unlocked by the user's PIN, "
                "and user-scoped English User Audit Activities."
            ),
            "figure_refs": [
                "setup_secure_pin_success.png",
                "reset_secure_pin_success.png",
                "user_dashboard.png",
                "user_profile_modal.png",
                "continuous_auth_page.png",
                "session_locked_modal.png",
                "user_audit_activities.png",
            ],
        },
        {
            "id": "8.5",
            "title": "Administrator SOC Portal, Live Feed, Threat Lab, Audit & Cloud Modules",
            "content": (
                "Figures 8.12 through 8.21 verify administrator login authentication, Command Center overview, searchable Live "
                "Zero Trust User Sessions feed, compact Threat Simulation & Response lab execution, safe user deletion confirmation, "
                "Asia/Kolkata immutable audit trail, AI & 500k CICIDS2017 Dataset Intelligence screen (Figure 8.18 reflects the "
                "Phase I 92.36% browser E2E capture, superseded on the backend by the Phase II 96.72% ensemble verified in API "
                "contract tests), Hybrid Cloud Gateway zone view, Federated Learning prototype monitor, and Swagger/OpenAPI docs."
            ),
            "figure_refs": [
                "admin_login_page.png",
                "admin_security_overview.png",
                "admin_live_threat_feed.png",
                "admin_threat_simulation.png",
                "admin_users_deleted.png",
                "admin_audit_logs.png",
                "admin_xai_dataset_intel.png",
                "admin_cloud_gateways.png",
                "admin_federated_learning.png",
                "fastapi_swagger_docs.png",
            ],
        },
    ],
}

CHAPTER_9 = {
    "title": "CHAPTER 9: RESULTS AND DISCUSSION",
    "sections": [
        {
            "id": "9.1",
            "title": "Authentication, Security & Operational Synthesis",
            "content": (
                "Combining Neon Auth Email OTP verification, bcrypt-hashed credentials and 6-digit Secure PINs, CSRF origin "
                "guards, persistent rate limiting, server-tracked JTI revocation, and HTTP 423 session locking closed every "
                "high-risk session vulnerability audited in Phase 1. Operators experienced zero friction on normal interactions, "
                "while invalid credentials, wrong PIN unlock probes, expired MFA challenges, and cross-role admin API attempts "
                "were deterministically blocked (HTTP 401/403/423)."
            ),
        },
        {
            "id": "9.2",
            "title": "Dual-Phase AI Detection Progression & Comparison Against Baseline Targets",
            "content": (
                "As synthesized in Table 9.1, upgrading from the Phase I `RFE-15 HistGradientBoosting` baseline (`92.36%` 17-class "
                "test accuracy, `88.90%` macro F1, `99.97%` binary accuracy with 20 false positives) to the Phase II 82-feature "
                "Optuna-tuned **XGBoost + LightGBM + CatBoost Soft-Voting Ensemble** lifted untouched 75,000-flow test performance "
                "to **96.72% 17-class accuracy** (+4.36 pts vs. Phase I), **96.70% weighted F1**, **95.42% macro F1** (+6.52 pts), "
                "**0.9991 OvR ROC-AUC**, and **100.00% binary attack detection** (`35,808 TP / 39,192 TN / 0 FP / 0 FN`) at "
                "**0.2651 ms/flow** batch inference latency."
            ),
            "table_ref": "table_9_1",
        },
        {
            "id": "9.3",
            "title": "Honest Architectural Boundaries & Known Limitations",
            "content": (
                "In strict adherence to empirical integrity, Table 9.2 explicitly delineates verified production components from "
                "local academic simulations, generalization limits, and unconfigured media models:\n"
                "1. Federated Learning Prototype: `FederatedLearningService` aggregates `SGDClassifier` updates across 4 local shards "
                "(30%/28%/22%/20%) in memory/DB without independent cloud network nodes or Differential Privacy (`differential_privacy_enabled=False`).\n"
                "2. Hybrid Cloud & Threat Simulation Scope: Local gateway routing checks and admin attack drills tag every record "
                "with `is_simulation=true` rather than spoofing external AWS/Azure VPC ingress telemetry.\n"
                "3. Media Inspection Disclosure: `ImageClassifierService` parses file headers and computes Shannon entropy cleanly, "
                "honestly reporting `'Evaluation dataset unavailable'` rather than faking pixel threat classification scores.\n"
                "4. Port-Shift Generalization & Hard Web-AI Overlap: Under Port-Bucket `GroupKFold`, mean accuracy drops to "
                "`82.83% (+/- 13.13%)` when whole service ports are omitted from training, and `WebAttack-AI-PromptInjection-2026` "
                "attains `67.93%` F1 due to statistical flow overlap with `DDoS-Adaptive-AI-2026`.\n"
                "5. External Auth Connectivity: Password/PIN recovery relies on live Neon Auth availability; transient OS DNS "
                "hiccups require Cloudflare DoH fallback (`backend/neon_network.py`)."
            ),
            "table_ref": "table_9_2",
        },
    ],
}

CHAPTER_10 = {
    "title": "CHAPTER 10: CONCLUSION AND FUTURE ENHANCEMENT",
    "sections": [
        {
            "id": "10.1",
            "title": "Conclusion",
            "content": (
                "This major project successfully designed, implemented, hardened, optimized, and verified the Adaptive Zero Trust-AI "
                "Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security. By fusing NIST SP 800-207 [1] "
                "PDP/PEP separation with continuous DOM behavioral telemetry, HTTP 423 session inactivity enforcement, Neon Auth "
                "OTP recovery, SHAP-aligned plain-English auditing, and an Optuna-tuned 82-feature **XGBoost + LightGBM + CatBoost "
                "Soft-Voting** network classifier (**96.72% 17-class test accuracy**, **95.42% macro F1**, **100.00% binary attack "
                "detection** with 0 FP / 0 FN, `0.2651 ms/flow`), the platform closes post-login identity exposure gaps while "
                "maintaining strict empirical honesty across 41 compiled Next.js routes, 112 FastAPI routes, and 83 offline-verified pytest checks."
            ),
        },
        {
            "id": "10.2",
            "title": "Future Enhancements",
            "content": (
                "Six targeted enhancements provide a direct roadmap from academic validation to multi-region production scale:\n"
                "1. Cross-Silo Federated Learning with Differential Privacy (DP-SGD) and cryptographic secure aggregation.\n"
                "2. Live Kubernetes Ingress / Envoy External Authorization (`ext_authz`) integration over mutual TLS (mTLS).\n"
                "3. Acquisition and stratified benchmarking of a licensed annotated media/steganography dataset for `ImageClassifierService`.\n"
                "4. Optional hardware-backed WebAuthn / FIDO2 passkey co-authentication alongside the 6-digit Secure PIN.\n"
                "5. Application-layer payload/sequence inspection targeting `WebAttack-AI-PromptInjection-2026` and unseen-port generalization.\n"
                "6. Standardized OpenTelemetry and SIEM/SOAR webhook connectors for external enterprise SOC correlation."
            ),
        },
    ],
}

APPENDICES = {
    "title": "APPENDICES",
    "sections": [
        {
            "id": "Appendix A",
            "title": "Representative Verified Implementation Snippets",
            "content": (
                "Below are concise excerpts directly reflecting verified Phase II ML pipeline inference and server-side Zero Trust lock guards."
            ),
            "code": (
                "# backend/ml_model_training.py - 82-Feature Pipeline & Optuna Soft-Voting\n"
                "class MLModelTrainer:\n"
                "    # States: Trained | Loaded | Not Trained | Error | Unavailable\n"
                "    def predict_threat(self, features: list[float]) -> dict:\n"
                "        x_eng = self.feature_pipeline.transform(features)\n"
                "        probs = self.best_model.predict_proba(x_eng)[0]\n"
                "        return {'attack_probability': float(1.0 - probs[self.benign_idx]),\n"
                "                'model': 'XGBoost + LightGBM + CatBoost Soft-Voting'}\n\n"
                "# backend/security.py - Server-Side Session Enforcement & HTTP 423 Lock Guard\n"
                "def enforce_active_session(session_row: dict):\n"
                "    if not session_row or session_row.get('session_status') == 'REVOKED':\n"
                "        raise HTTPException(status_code=401, detail='Session invalid or revoked')\n"
                "    if session_row.get('session_status') == 'LOCKED':\n"
                "        raise HTTPException(status_code=423, detail='Session locked due to inactivity')"
            ),
        },
        {
            "id": "Appendix B",
            "title": "Complete Verified FastAPI Endpoint Inventory Summary (112 Routes)",
            "content": (
                "- Identity & Recovery (`/api/auth/*`): `register`, `verify-email`, `login`, `login-mfa-complete`, "
                "`setup-secure-pin`, `request-pin-setup-token`, `forgot-password`, `verify-reset-otp`, `reset-password`, "
                "`forgot-secure-pin`, `verify-secure-pin-otp`, `reset-secure-pin`, `refresh`, `logout`, `me`.\n"
                "- Continuous & Session (`/api/continuous/*`, `/api/session/*`): `events`, `status`, `step-up`, `heartbeat`, "
                "`lock`, `unlock`.\n"
                "- Zero Trust, XAI, Cloud & Simulation (`/api/policies*`, `/api/explainability/*`, `/api/cloud/*`, "
                "`/api/simulation/scenario`, `/api/federated/*`): RBAC-protected evaluations and persistence routes.\n"
                "- Admin SOC Operations (`/api/admin/*`): `login`, `logout`, `users`, `sessions`, `policies`, `audit/logs`, "
                "`reports/activity-statement`, `ai-monitoring/overview`, `train`, `reload`, `image-classify`, `metrics/*`."
            ),
        },
        {
            "id": "Appendix C",
            "title": "Sanitized Deployment & Environment Configuration Reference",
            "content": (
                "Required runtime environment variables (stored strictly in untracked `.env` files, never committed in plaintext):\n"
                "- `DATABASE_URL`: PostgreSQL connection string with TLS (`sslmode=require`) for Neon Cloud persistence.\n"
                "- `NEON_AUTH_BASE_URL` & `NEON_AUTH_JWKS_URL`: Managed Neon Auth service base URL and JWKS public key URL.\n"
                "- `SECRET_KEY`, `ADMIN_ACCESS_KEY`, `ADMIN_SESSION_SECRET`: High-entropy server secrets.\n"
                "- `BACKEND_URL` & `NEXT_PUBLIC_API_URL`: FastAPI origin consumed by Next.js BFF proxies (e.g. `http://127.0.0.1:8000`).\n"
                "- Optional transactional overrides (NOT required for Secure PIN Reset, which reuses Neon Auth Sign-In OTP)."
            ),
        },
    ],
}

TABLES_CH7_TO_CH9 = {
    "table_7_1": {
        "caption": "Table 7.1: CICIDS2017 Unified Dataset Verification & Provenance Breakdown (500,000 Flows)",
        "headers": ["Class Label", "Flow Count", "Share (%)", "Dataset Provenance"],
        "rows": [
            ["BENIGN", "261,278", "52.26%", "Original CICIDS2017 Baseline"],
            ["DDoS-HTTP3-RapidReset-2026", "41,145", "8.23%", "Extended 2026 Threat Variant"],
            ["DoS Hulk", "35,417", "7.08%", "Original CICIDS2017 Attack"],
            ["DDoS-Adaptive-AI-2026", "33,516", "6.70%", "Extended 2026 Threat Variant"],
            ["Infiltration-AI-StealthC2-2026", "33,516", "6.70%", "Extended 2026 Threat Variant"],
            ["PortScan", "25,296", "5.06%", "Original CICIDS2017 Attack"],
            ["DDoS", "20,961", "4.19%", "Original CICIDS2017 Attack"],
            ["WebAttack-AI-PromptInjection-2026", "18,259", "3.65%", "Extended 2026 Threat Variant"],
            ["DoS GoldenEye / slowloris / Slowhttptest", "12,027", "2.41%", "Original CICIDS2017 DoS Group (4,443 + 3,813 + 3,771)"],
            ["Web Attack (Brute Force / XSS / SQLi)", "9,304", "1.86%", "Original CICIDS2017 Web Attacks (3,211 + 3,091 + 3,002)"],
            ["Bot / Infiltration / Heartbleed", "9,281", "1.86%", "Original CICIDS2017 Specialized (3,275 + 3,005 + 3,001)"],
        ],
    },
    "table_7_2": {
        "caption": "Table 7.2: Dual-Phase 17-Class Classifier Benchmark Results (Phase I Baseline & Phase II Optuna 7-Model Suite)",
        "headers": ["Phase / Classifier Algorithm", "Train Acc", "Val Acc", "Test Acc", "Weighted F1", "Macro F1", "OvR ROC-AUC"],
        "rows": [
            ["Phase I: Linear SVM (SGD, RFE-15)", "49.70%", "49.82%", "49.92%", "53.53%", "31.83%", "0.8669"],
            ["Phase I: Random Forest (RFE-15)", "96.56%", "92.28%", "92.53%", "92.13%", "88.57%", "0.9960"],
            ["Phase I: HistGradientBoosting (Report1 Best)", "93.62%", "92.41%", "92.36%", "92.35%", "88.90%", "0.9965"],
            ["Phase II: Random Forest (Optuna, 82 Feats)", "98.92%", "95.14%", "95.27%", "95.09%", "93.12%", "0.9980"],
            ["Phase II: CatBoost (Optuna, 82 Feats)", "96.44%", "95.90%", "95.79%", "95.80%", "94.15%", "0.9988"],
            ["Phase II: HistGradientBoosting (Optuna, 82)", "98.13%", "96.43%", "96.53%", "96.55%", "95.25%", "0.9991"],
            ["Phase II: XGBoost (Optuna, 82 Feats)", "99.98%", "96.56%", "96.57%", "96.54%", "95.12%", "0.9991"],
            ["Phase II: XGBoost + Random Forest (82)", "99.98%", "96.54%", "96.58%", "96.54%", "95.13%", "0.9990"],
            ["Phase II: LightGBM (Optuna, 82 Feats)", "100.00%", "96.61%", "96.72%", "96.69%", "95.33%", "0.9991"],
            ["Phase II: XGB+LGB+Cat Soft-Voting (Winner)", "99.98%", "96.67%", "96.72%", "96.70%", "95.42%", "0.9991"],
        ],
    },
    "table_7_3": {
        "caption": "Table 7.3: Phase II Binary Benign-vs-Attack Detection Performance & Confusion Matrix Statistics (75,000 Test Flows)",
        "headers": ["Classifier (Phase II, 82 Feats)", "Binary Acc", "Attack Precision", "Attack Recall", "Benign FPR", "CM (TP / TN / FP / FN)", "Latency/Flow"],
        "rows": [
            ["XGB+LGB+Cat Soft-Voting (Winner)", "100.00%", "100.00%", "100.00%", "0.00%", "35,808 / 39,192 / 0 / 0", "0.2651 ms"],
            ["LightGBM (Optuna)", "100.00%", "100.00%", "100.00%", "0.00%", "35,808 / 39,192 / 0 / 0", "0.2083 ms"],
            ["XGBoost + Random Forest", "100.00%", "100.00%", "100.00%", "0.00%", "35,808 / 39,192 / 0 / 0", "0.0483 ms"],
            ["XGBoost (Optuna)", "100.00%", "100.00%", "100.00%", "0.00%", "35,808 / 39,192 / 0 / 0", "0.0320 ms"],
            ["HistGradientBoosting (Optuna)", "100.00%", "100.00%", "100.00%", "0.00%", "35,808 / 39,191 / 1 / 0", "0.2102 ms"],
            ["CatBoost (Optuna)", "99.98%", "99.96%", "100.00%", "0.03%", "35,808 / 39,179 / 13 / 0", "0.0069 ms"],
            ["Random Forest (Optuna)", "99.94%", "100.00%", "99.88%", "0.00%", "35,766 / 39,191 / 1 / 42", "0.0127 ms"],
            ["Phase I HistGB (RFE-15 Baseline)", "99.97%", "99.94%", "100.00%", "0.05%", "35,808 / 39,172 / 20 / 0", "0.1360 ms"],
        ],
    },
    "table_7_4": {
        "caption": "Table 7.4: Top 15 Selected Features (82-Feature Phase II Pipeline) & Cross-Validation Audit",
        "headers": ["Rank", "Feature Name", "Importance", "Rank", "Feature / CV Audit Metric", "Value / Weight"],
        "rows": [
            ["1", "RST Flag Count", "0.2107", "9", "Fwd Packet Length Min", "0.0219"],
            ["2", "CWE Flag Count", "0.1473", "10", "Min Packet Length", "0.0214"],
            ["3", "Fwd URG Flags", "0.1213", "11", "Down/Up Ratio", "0.0194"],
            ["4", "ECE Flag Count", "0.0923", "12", "FIN Flag Count", "0.0148"],
            ["5", "min_seg_size_forward", "0.0776", "13", "Destination Port (Ablation: 95.99% w/o)", "0.0128"],
            ["6", "Eng_PSH_Per_Pkt", "0.0342", "14", "Avg Fwd Segment Size / Fwd/Bwd Pkts", "0.0103 / 0.0100"],
            ["7", "Init_Win_bytes_backward", "0.0238", "CV1", "Stratified 3-Fold / In-Fold SMOTE CV", "95.68% / 95.67%"],
            ["8", "Bwd Packet Length Max", "0.0226", "CV2", "Port-Bucket GroupKFold (Out-of-Port)", "82.83% (+/-13.1%)"],
        ],
    },
    "table_7_5": {
        "caption": "Table 7.5: Five-State ML Model Governance Telemetry Exposure",
        "headers": ["Model Lifecycle State", "Condition Trigger", "Admin / UI Metric Representation"],
        "rows": [
            ["Trained", "Stratified fit & evaluation JSON persisted", "Full accuracy, F1, ROC-AUC, feature weights & timestamp"],
            ["Loaded", "Serialized joblib artifacts verified on boot", "Active classifier metadata & warm status badge"],
            ["Not Trained", "Artifacts missing from models directory", "Explicit 'Not Trained' alert with null-safe placeholders"],
            ["Error", "Corrupt pickle or schema mismatch detected", "Sanitized diagnostic error state (never exposes tracebacks)"],
            ["Unavailable", "No lawful labeled dataset exists (Media Check)", "Explicit disclosure banner without invented accuracy figures"],
        ],
    },
    "table_8_1": {
        "caption": "Table 8.1: Security Hardening Verification Matrix (M1-M10 & Session Controls)",
        "headers": ["Control ID", "Vulnerability Domain", "Verified Remediation & Enforcement Result"],
        "rows": [
            ["M1", "Public Telemetry Exposure", "Enforced JWT/Admin cookie RBAC across `/api/dashboard/summary`, `/api/cloud/gateway/telemetry`, etc."],
            ["M2", "PIN Setup Hardening", "Zero default PINs; enforced verified email, 15m challenge token + 6m window, bcrypt hashing & lockouts."],
            ["M3", "Session & Token Binding", "JTI revocation table + active-session checks + HTTP 423 inactivity lock enforcement."],
            ["M4", "Neon Auth JWKS", "Strict RS256/EdDSA JWKS signature validation; DoH fallback on local DNS failure."],
            ["M5", "MFA & Challenge Replay", "Atomic `consumed_at IS NULL` conditional updates blocking concurrent replay attacks."],
            ["M6", "CSRF & Body Caps", "Origin/Referer validation on cookie-authenticated writes + 12 MB request size cap."],
            ["M7", "Persistent Rate Limiting", "SQL-backed rate_limit_buckets throttling OTP, PIN, login, and password resets."],
            ["M8-M10", "Admin Keys & Self-Service", "Constant-time admin secret compare, Signed HttpOnly cookies & isolated user audit views."],
        ],
    },
    "table_8_2": {
        "caption": "Table 8.2: Consolidated Automated Build, Pytest & Playwright Chromium E2E Results",
        "headers": ["Verification Suite", "Execution Command / Scope", "Observed Result", "Notes / Caveats"],
        "rows": [
            ["Next.js Production Build", "`npm --prefix frontend run build`", "41 / 41 routes built", "Verified post-ML dashboard & API upgrades."],
            ["Phase II ML & Gateway Tests", "`test_ml_pipeline.py` + gateway + policy", "11 / 11 passed", "Verified 82-feature pipeline, simulation flags & rules."],
            ["Full Offline Backend Suite", "`pytest tests/ -q` (86 tests across 13 suites)", "83 passed, 3 failed", "All 3 failures are `[LIVE NEON]` DNS tests in offline sandbox."],
            ["Live FastAPI ASGI Check", "Overview, Research Metrics, Summary & Comparison", "4 / 4 HTTP 200 OK", "Verified Phase II 96.72% Soft-Voting JSON contracts."],
            ["Playwright Browser E2E", "`testing/e2e/run_e2e_suite.py` (Chrome)", "12 / 12 specs passed (4.8m)", "Real Neon PostgreSQL + UI/Auth/PIN/RBAC/Admin checks."],
        ],
    },
    "table_9_1": {
        "caption": "Table 9.1: Empirical Comparison Against Published Baseline Targets & Existing Static Systems",
        "headers": ["Evaluation Metric", "Base Paper / IEEE Baseline", "Phase I HistGB (RFE-15)", "Phase II Soft-Voting (82 Feats)"],
        "rows": [
            ["Multi-Class Test Accuracy (17-Cls)", "~92.4% / 92.0%", "92.36% (Macro F1: 88.90%)", "96.72% (Macro F1: 95.42%)"],
            ["Weighted Attack Recall", "~84.1% / 85.0%", "92.36% Weighted / 100.0% Bin", "96.72% Weighted / 100.00% Bin"],
            ["Benign False Positive Rate", "~6.8% / 5.0%", "0.05% (20 / 39,192 Test Benign)", "0.00% (0 / 39,192 Test Benign)"],
            ["Weighted F1-Score & ROC-AUC", "~88.2% (0.915 AUC)", "92.35% (0.9965 OvR AUC)", "96.70% (0.9991 OvR ROC-AUC)"],
            ["Per-Flow Inference Latency", "~85 ms - 150 ms", "0.1360 ms per test flow", "0.2651 ms Soft-Voting (CatBoost 0.0069 ms)"],
            ["Continuous Post-Login Lock", "Absent / Point-in-time", "Active DOM + HTTP 423 + PIN", "Active DOM + HTTP 423 Lock + PIN"],
        ],
    },
    "table_9_2": {
        "caption": "Table 9.2: Transparent Boundary Classification: Production Features vs. Simulated Prototypes",
        "headers": ["Subsystem", "Classification", "Technical Reality & Honest Scope"],
        "rows": [
            ["Identity, Neon Auth, 6-Digit PIN & JWT", "Production Implementation", "Live Neon Postgres, bcrypt, JWKS/HS256 & Neon Auth OTP workflows."],
            ["Continuous Auth & HTTP 423 Lock", "Production Implementation", "Real DOM event cadence + server inactivity enforcement & PIN unlock."],
            ["CICIDS2017 Phase II ML & XAI Storage", "Production Pipeline", "Verified 500k splits, 82 features, Optuna Soft-Voting (96.72%) & SHAP XAI."],
            ["Admin SOC Portal & PDF Reports", "Production Implementation", "Live PostgreSQL user/policy/session/audit tables & ReportLab PDF exports."],
            ["Federated Learning (4-Node FedAvg)", "Local Simulation Prototype", "Trains 4 heterogeneous splits locally (`differential_privacy_enabled: False`)."],
            ["Hybrid Cloud & Threat Simulation", "Local Policy Simulation", "Evaluates zone rules & logs records cleanly tagged `is_simulation=true`."],
            ["Uploaded Image Inspection", "Metadata Prototype", "Extracts dimensions & entropy safely; discloses `'Evaluation dataset unavailable'`."],
        ],
    },
}
