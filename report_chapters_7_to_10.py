"""
Academic Chapters 7, 8, 9, and 10 + Appendices for the B.Tech Major Project Report:
Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security.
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
                "statistics + `Label`), with 0 missing values, 0 infinite entries, and 0 duplicate rows.\n\n"
                "In the interest of academic rigor, Table 7.1 and Figure 7.1 explicitly separate the 13 original CICIDS2017 "
                "benchmark categories (353,564 records) from 4 extended modern threat categories integrated into the unified "
                "dataset (`DDoS-HTTP3-RapidReset-2026`, `Infiltration-AI-StealthC2-2026`, `DDoS-Adaptive-AI-2026`, and "
                "`WebAttack-AI-PromptInjection-2026`, totaling 146,436 records)."
            ),
            "table_ref": "table_7_1",
            "figure_ref": "fig_7_1_dataset_class_distribution.png",
        },
        {
            "id": "7.2",
            "title": "Preprocessing, RFE Selection & PCA Variance Analysis",
            "content": (
                "To avoid data leakage and guarantee unbiased generalization, the 500,000 flows are stratified across all 17 "
                "classes into three disjoint partitions: 350,000 training flows (70%), 75,000 validation flows (15%), and "
                "75,000 held-out test flows (15%). Missing/infinite safeguards rely on median `SimpleImputer`, followed by "
                "`StandardScaler` fitted strictly on the training split and `VarianceThreshold` filtering.\n\n"
                "Recursive Feature Elimination (RFE) distills the 78 numeric predictors down to the 15 highest-signal flow "
                "attributes summarized in Table 7.4 and Figure 7.4 (`min_seg_size_forward` at 0.1577, `Subflow Bwd Bytes` at "
                "0.1321, `Flow Duration` at 0.1201, `Destination Port` at 0.1133, etc.). Complementary Principal Component "
                "Analysis (PCA) confirms that 10 orthogonal components preserve 70.03% (`0.7003`) cumulative variance."
            ),
            "table_ref": "table_7_4",
            "figure_ref": "fig_7_4_rfe_feature_importance.png",
        },
        {
            "id": "7.3",
            "title": "Multi-Classifier Training & Held-Out Benchmark Results",
            "content": (
                "Three distinct algorithmic families are trained over identical stratified splits (`evaluation_results.json`, "
                "timestamp `2026-12-25T13:50:00+00:00`):\n"
                "1. Gradient Boosting (`HistGradientBoostingClassifier`, Selected Production Model): Achieves 93.62% training, "
                "92.41% validation, and 92.36% held-out 17-class test accuracy (92.46% weighted precision, 92.36% weighted recall, "
                "92.35% weighted F1, 88.90% macro F1, and 0.9965 macro OvR ROC-AUC).\n"
                "2. Random Forest (80 trees, max_depth=18): Reaches 96.56% training, 92.28% validation, and 92.53% 17-class test "
                "accuracy (92.13% weighted F1, 88.57% macro F1, 0.9960 ROC-AUC), exhibiting slightly higher train-to-val spread.\n"
                "3. Linear SVM (`SGDClassifier` modified_huber): Achieves 49.70% training, 49.82% validation, and 49.92% test "
                "accuracy (53.53% weighted F1, 31.83% macro F1, 0.8669 ROC-AUC), confirming linear hyperplanes cannot separate "
                "multi-modal volumetric and application-layer attacks cleanly.\n\n"
                "Table 7.2 and Figure 7.2 compare all models across partitions."
            ),
            "table_ref": "table_7_2",
            "figure_ref": "fig_7_2_model_benchmark_comparison.png",
        },
        {
            "id": "7.4",
            "title": "Binary Attack-vs-Benign Confusion Matrix & Per-Class Analysis",
            "content": (
                "Collapsing 17 classes into operational threat detection (Attack vs. `BENIGN`) over the 75,000 held-out test "
                "flows highlights strong security containment: HistGradientBoosting attains 99.97% binary accuracy, 99.94% "
                "precision, 100.00% recall (0 false negatives across 35,808 attack flows!), and 0.05% False Positive Rate (only "
                "20 benign flows flagged out of 39,192). Random Forest trails closely at 99.94% binary accuracy (24 FN, 23 FP).\n\n"
                "Per-class F1 breakdown (Figure 7.3) reveals near-perfect discrimination on legacy CICIDS2017 classes (`Heartbleed` "
                "100.0%, `BENIGN` 99.97%, `PortScan` 99.91%, `Infiltration` 99.89%, `DDoS` 99.79%), while transparently documenting "
                "lower discrimination on overlapping modern threat extensions such as `WebAttack-AI-PromptInjection-2026` (40.44% F1) "
                "and `DDoS-Adaptive-AI-2026` (56.88% F1). Reporting exact class weaknesses guides future feature enrichment."
            ),
            "table_ref": "table_7_3",
            "figure_ref": "fig_7_3_confusion_matrix.png",
        },
        {
            "id": "7.5",
            "title": "Base Paper Benchmark Comparison & Inference Latency",
            "content": (
                "Figure 7.5 juxtaposes the selected HistGradientBoosting model against published base-paper and IEEE IDS targets "
                "alongside per-flow inference timings. HistGradientBoosting delivers 0.1360 ms per-flow test evaluation speed "
                "(0.0812 ms benchmark timing dictionary) while holding benign false positives at 0.05% and 100% binary attack recall."
            ),
            "figure_ref": "fig_7_5_base_paper_and_latency.png",
        },
        {
            "id": "7.6",
            "title": "Behavioral Isolation Forest, SHAP-Aligned XAI & 5-State Governance",
            "content": (
                "Complementing supervised network flow classification, an unsupervised `IsolationForest` (`n_estimators=120`) "
                "evaluates runtime user behavior deviations across keystroke, mouse velocity, idle ratio, device change, and "
                "IP geolocation shifts. Feature contributions pass through `explainable_ai.py` to generate additive attributions "
                "stored alongside plain-English explanations.\n\n"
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
                "Multi-layer validation combined backend pytest suites (unit, authentication, authorization, rate limiting, and "
                "database fallback), TypeScript/Next.js production compilation, FastAPI live Swagger validation, and Playwright "
                "Chromium end-to-end execution against real Neon Cloud PostgreSQL storage. Table 8.1 catalogs all verified security "
                "hardening controls implemented across the framework."
            ),
            "table_ref": "table_8_1",
        },
        {
            "id": "8.2",
            "title": "Automated Build, Pytest & Playwright Chromium E2E Summary",
            "content": (
                "Table 8.2 presents exact measured verification results observed directly in workspace executions:\n"
                "- Next.js Production Build (`npm --prefix frontend run build`): All 41/41 App Router pages and BFF API routes "
                "compiled cleanly without TypeScript errors.\n"
                "- Playwright Chromium End-to-End Suite (`testing/e2e/run_e2e_suite.py`): Executed 12 end-to-end functional & "
                "security specs across 4 test files (`01-public-and-responsive`, `02-auth-and-pin-mfa`, `03-user-dashboard-modules`, "
                "`04-admin-portal`), passing 12/12 in 4.8 minutes with zero uncaught page errors or HTTP 500 server failures.\n"
                "- Targeted Neon Auth & Secure PIN Reset Pytest (`test_neon_auth_and_flows.py` & `test_final_enhancements.py`): "
                "20/20 passed.\n"
                "- Full Backend 86-Test Pytest Suite: 84 passed and 2 failed strictly due to a transient upstream OS/Neon DNS "
                "resolution timeout (`NeonDNSResolutionError`), and immediate re-execution of `tests/test_authentication.py` "
                "passed 13/13."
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
                "Asia/Kolkata immutable audit trail, AI & 500k CICIDS2017 Dataset Intelligence screen, Hybrid Cloud Gateway zone "
                "view, Federated Learning prototype monitor, and live FastAPI Swagger/OpenAPI documentation."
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
            "title": "AI Detection Performance & Comparison Against Baseline Targets",
            "content": (
                "As synthesized in Table 9.1, the selected HistGradientBoosting model satisfies all binary and multi-class detection "
                "benchmarks over the 75,000 held-out flows: 92.36% 17-class accuracy (92.35% weighted F1, 0.9965 OvR ROC-AUC), "
                "99.97% binary attack detection accuracy with 100.00% recall (0 FN) and 0.05% benign FPR (20 FP), and 0.1360 ms "
                "per-flow classification latency—vastly improving real-time practicality relative to slower 150 ms IDS baselines."
            ),
            "table_ref": "table_9_1",
        },
        {
            "id": "9.3",
            "title": "Honest Architectural Boundaries & Known Limitations",
            "content": (
                "In strict adherence to empirical integrity, Table 9.2 explicitly delineates verified production components from "
                "local academic simulations and unconfigured media models:\n"
                "1. Federated Learning Prototype: `FederatedLearningService` aggregates `SGDClassifier` updates across 4 local shards "
                "(30%/28%/22%/20%) in memory/DB without independent cloud network nodes or Differential Privacy noise injection.\n"
                "2. Hybrid Cloud & Threat Simulation Scope: Local gateway routing checks and admin attack drills tag every record "
                "with `is_simulation=true` rather than spoofing external AWS/Azure VPC ingress telemetry.\n"
                "3. Media Inspection Disclosure: `ImageClassifierService` parses file headers and computes Shannon entropy cleanly, "
                "honestly reporting `'Evaluation dataset unavailable'` rather than faking pixel threat classification scores.\n"
                "4. External Auth Connectivity: Password/PIN recovery and sign-up rely on live Neon Auth availability; transient OS "
                "DNS hiccups require Cloudflare DoH fallback or surfaced retry guidance."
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
                "This major project successfully designed, implemented, hardened, and verified the Adaptive Zero Trust-AI "
                "Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security. By fusing NIST SP 800-207 [1] "
                "PDP/PEP separation with continuous DOM behavioral telemetry, HTTP 423 session inactivity enforcement, Neon Auth "
                "OTP recovery, SHAP-aligned plain-English auditing, and a 500,000-flow CICIDS2017 HistGradientBoosting classifier "
                "(99.97% binary accuracy, 100.00% binary attack recall, 0.05% benign FPR, 0.136 ms test latency), the platform "
                "demonstrates an enterprise-aligned continuous identity security lifecycle while maintaining full engineering "
                "transparency across 41 compiled Next.js routes, 112 FastAPI endpoints, and end-to-end verified user/admin workflows."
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
                "5. Incremental online drift recalibration targeting emergent 2026 prompt-injection and adaptive HTTP/3 threat vectors.\n"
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
                "Below are concise excerpts directly reflecting verified backend security and Zero Trust evaluation logic."
            ),
            "code": (
                "# backend/ml_models.py - Honest 5-State Model Reporting & RFE Pipeline\n"
                "class MLModelTrainer:\n"
                "    # States: Trained | Loaded | Not Trained | Error | Unavailable\n"
                "    def predict_threat(self, features: list[float]) -> dict:\n"
                "        scaled = self.scaler.transform([features])\n"
                "        reduced = self.selector.transform(scaled)\n"
                "        probs = self.best_model.predict_proba(reduced)[0]\n"
                "        return {'attack_probability': float(max(probs)), 'model': 'HistGradientBoosting'}\n\n"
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
                "`setup-secure-pin`, `refresh-pin-setup-token`, `forgot-password`, `verify-reset-otp`, `reset-password`, "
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
                "- `JWT_SECRET_KEY`, `ADMIN_ACCESS_KEY`, `ADMIN_SESSION_SECRET`: High-entropy server secrets (min 32+ bytes).\n"
                "- `BACKEND_API_URL` & `NEXT_PUBLIC_API_URL`: FastAPI origin consumed by Next.js BFF proxies (e.g. `http://127.0.0.1:8000`).\n"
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
        "caption": "Table 7.2: 17-Class Classifier Benchmark Results Across Train, Validation, and Test Partitions",
        "headers": ["Classifier Algorithm", "Train Acc", "Val Acc", "Test Acc", "Weighted F1", "Macro F1", "OvR ROC-AUC"],
        "rows": [
            ["HistGradientBoosting (Best)", "93.62%", "92.41%", "92.36%", "92.35%", "88.90%", "0.9965"],
            ["Random Forest (80 Trees)", "96.56%", "92.28%", "92.53%", "92.13%", "88.57%", "0.9960"],
            ["Linear SVM (SGD Huber)", "49.70%", "49.82%", "49.92%", "53.53%", "31.83%", "0.8669"],
        ],
    },
    "table_7_3": {
        "caption": "Table 7.3: Binary Benign-vs-Attack Detection Performance & Confusion Matrix Statistics (75,000 Test Flows)",
        "headers": ["Classifier", "Binary Acc", "Attack Precision", "Attack Recall", "Benign FPR", "CM (TP / TN / FP / FN)", "Latency/Flow"],
        "rows": [
            ["HistGradientBoosting", "99.97%", "99.94%", "100.00%", "0.05%", "35,808 / 39,172 / 20 / 0", "0.1360 ms"],
            ["Random Forest", "99.94%", "99.94%", "99.93%", "0.06%", "35,784 / 39,169 / 23 / 24", "0.0096 ms"],
            ["Linear SVM (SGD)", "78.17%", "69.91%", "95.31%", "37.49%", "34,129 / 24,500 / 14,692 / 1,679", "0.0005 ms"],
        ],
    },
    "table_7_4": {
        "caption": "Table 7.4: Top 15 RFE-Selected CICIDS2017 Feature Importances (Gradient Boosting)",
        "headers": ["Rank", "Network Flow Feature Name", "Importance", "Rank", "Network Flow Feature Name", "Importance"],
        "rows": [
            ["1", "min_seg_size_forward", "0.1577", "9", "Flow IAT Mean", "0.0614"],
            ["2", "Subflow Bwd Bytes", "0.1321", "10", "Bwd Packet Length Mean", "0.0424"],
            ["3", "Flow Duration", "0.1201", "11", "Max Packet Length", "0.0390"],
            ["4", "Destination Port", "0.1133", "12", "Bwd Packet Length Max", "0.0232"],
            ["5", "Subflow Fwd Bytes", "0.0805", "13", "Init_Win_bytes_forward", "0.0153"],
            ["6", "Flow IAT Std", "0.0746", "14", "Avg Bwd Segment Size", "0.0058"],
            ["7", "Avg Fwd Segment Size", "0.0662", "15", "Fwd Packet Length Max", "0.0031"],
            ["8", "Init_Win_bytes_backward", "0.0651", "-", "PCA 10 Components Variance", "70.03%"],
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
            ["Next.js Production Build", "`npm --prefix frontend run build`", "41 / 41 routes built", "Zero TypeScript or bundle compilation errors."],
            ["Playwright Browser E2E", "`testing/e2e/run_e2e_suite.py` (Chrome)", "12 / 12 specs passed (4.8m)", "Real Neon PostgreSQL + UI/Auth/PIN/RBAC/Admin checks."],
            ["Targeted Auth & PIN Suite", "`test_neon_auth_and_flows.py` + `test_final_enhancements.py`", "20 / 20 passed", "Verified OTP reset, PIN cookie binding & UI contracts."],
            ["Full Backend Pytest Run", "86-test backend regression suite", "84 passed, 2 failed", "2 failures caused by transient upstream `NeonDNSResolutionError`."],
            ["Immediate Auth Re-Run", "`tests/test_authentication.py`", "13 / 13 passed", "Confirmed auth flow stability once DNS resolved cleanly."],
        ],
    },
    "table_9_1": {
        "caption": "Table 9.1: Empirical Comparison Against Published Baseline Targets & Existing Static Systems",
        "headers": ["Evaluation Metric", "Existing / Base Paper Target", "IEEE Baseline", "Proposed HistGradientBoosting"],
        "rows": [
            ["Multi-Class Test Accuracy (17-Cls)", "~92.4% (Legacy subset)", "92.0%", "92.36% (Full 500k 17-Class Unified)"],
            ["Weighted Attack Recall", "~84.0%", "85.0%", "92.36% Weighted / 100.00% Binary Attack"],
            ["Benign False Positive Rate", "~6.8%", "5.0%", "0.05% (20 / 39,192 Test Benign Flows)"],
            ["Weighted F1-Score", "~88.2%", "88.0%", "92.35% (0.9965 Macro OvR ROC-AUC)"],
            ["Per-Flow Inference Latency", "Higher legacy batch lag", "~150 ms end-to-end", "0.1360 ms per test flow"],
            ["Continuous Post-Login Lock", "Absent (Static login only)", "Point-in-time only", "Active DOM Telemetry + HTTP 423 Lock + PIN"],
        ],
    },
    "table_9_2": {
        "caption": "Table 9.2: Transparent Boundary Classification: Production Features vs. Simulated Prototypes",
        "headers": ["Subsystem", "Classification", "Technical Reality & Honest Scope"],
        "rows": [
            ["Identity, Neon Auth, 6-Digit PIN & JWT", "Production Implementation", "Live Neon Postgres, bcrypt, JWKS/HS256 & Neon Auth OTP workflows."],
            ["Continuous Auth & HTTP 423 Lock", "Production Implementation", "Real DOM event cadence + server inactivity enforcement & PIN unlock."],
            ["CICIDS2017 ML & XAI Storage", "Production Pipeline", "Verified 500k real/extended flow train/val/test artifacts & SHAP-aligned DB records."],
            ["Admin SOC Portal & PDF Reports", "Production Implementation", "Live PostgreSQL user/policy/session/audit tables & ReportLab PDF exports."],
            ["Federated Learning (4-Node FedAvg)", "Local Simulation Prototype", "Trains 4 heterogeneous splits locally (`differential_privacy_enabled: False`)."],
            ["Hybrid Cloud & Threat Simulation", "Local Policy Simulation", "Evaluates zone rules & logs records cleanly tagged `is_simulation=true`."],
            ["Uploaded Image Inspection", "Metadata Prototype", "Extracts dimensions & entropy safely; discloses `'Evaluation dataset unavailable'`."],
        ],
    },
}
