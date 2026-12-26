# Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security

**Authors:** [Candidate Name], [Project Supervisor / Guide Name]  
Department of Computer Science and Engineering  
[College / University Name], [City, State, Country]  
Emails: [candidate.email@institution.edu], [supervisor.email@institution.edu]

---

**Abstract—** Static perimeter network defenses and one-time login verification leave hybrid-cloud sessions vulnerable to credential theft, token hijacking, unattended workstation misuse, and multi-vector network intrusions. This paper presents the design, formal risk modeling, security hardening, and dual-phase empirical evaluation of an Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication aligned with NIST SP 800-207 and Gartner's CARTA paradigm. The implemented four-tier platform integrates a Next.js 14.2 continuous behavioral agent, a FastAPI 0.115 Policy Enforcement Point (PEP), an autonomous Policy Decision Point (PDP), Neon Auth OTP identity verification with user-defined bcrypt 6-digit Secure PIN factors, HTTP 423 session inactivity enforcement, and Neon Cloud PostgreSQL storage with automatic SQLite fallback. Artificial intelligence threat screening couples an unsupervised Isolation Forest behavioral drift detector with supervised 17-class network intrusion classification over a cleaned 500,000-flow CICIDS2017 Unified Dataset (13 original benchmark categories and 4 extended 2026 threat classes, 0 duplicates, 0 conflicting labels). Using identical leak-free stratified splits (350,000 train / 75,000 validation / 75,000 untouched test), Phase I baseline evaluation (RFE-15 + PCA-10) recorded 92.36% multi-class accuracy (HistGradientBoosting, 99.97% binary attack accuracy, 0.1360 ms/flow latency). Subsequent Phase II pipeline optimization—removing 8 zero-variance columns, engineering 12 row-wise kinematic flow ratios (82 features), and tuning 7 models and ensembles via Optuna with balanced class weights—raised untouched 17-class test accuracy to 96.72% (95.42% macro F1, 0.9991 OvR ROC-AUC) and 100.00% binary attack detection (0 FP / 0 FN, 0.2651 ms/flow) using an XGBoost + LightGBM + CatBoost Soft-Voting ensemble, complemented by SHAP-aligned plain-English Explainable AI (XAI) auditing and explicit boundary separation of simulated hybrid-cloud and four-node FedAvg prototype modules.

**Index Terms—** *Zero Trust Architecture, Continuous Authentication, Multi-Factor Authentication, Adaptive Risk Scoring, CICIDS2017, HistGradientBoosting, Soft-Voting Ensemble, Isolation Forest, Explainable AI, Hybrid Cloud Security.*

---

## I. Introduction

Enterprise application delivery has migrated decisively from isolated on-premises Local Area Networks to distributed hybrid-cloud topologies spanning cloud identity providers, managed databases, microservice APIs, and remote client endpoints. Conventional castle-and-moat defenses assumed implicit internal trust once a session crossed an edge firewall or validated a password. However, stolen bearer tokens, phishing, session hijacking, and insider lateral movement exploit this implicit post-login trust window.

Zero Trust Architecture (ZTA), formalized in NIST SP 800-207 [1], replaces perimeter-based assumptions with continuous per-session verification enforced by decoupled Policy Decision Point (PDP) and Policy Enforcement Point (PEP) components. Complemented by Gartner's Continuous Adaptive Risk and Trust Assessment (CARTA) model [14], identity assurance becomes a persistent feedback loop rather than a static t=0 login gate. Prior project milestones (documented in our 83-page major project report [Report Baseline]) established a verified full-stack platform uniting Neon Auth OTP recovery, 6-digit Secure PIN factors, Isolation Forest behavioral scoring, and a 17-class CICIDS2017 RFE-15 HistGradientBoosting classifier achieving 92.36% test accuracy. Building rigorously on identical stratified partitions, our subsequent Phase II ML optimization expanded feature retention to 82 clean and kinematic flow attributes with Optuna-tuned boosting ensembles, lifting 17-class test accuracy to 96.72% while retaining strict engineering honesty between production security controls and local research simulations.

![Fig. 1. Overall 4-tier Adaptive Zero Trust-AI system architecture separating presentation, PEP middleware, PDP AI engines, and persistent/managed identity stores.](diagrams/diag_1_overall_architecture.png)
*Fig. 1. Overall 4-tier Adaptive Zero Trust-AI system architecture separating presentation, PEP middleware, PDP AI engines, and persistent/managed identity stores.*

## II. Related Work

Kindervag [13] and Rose et al. [1] established the architectural tenets of Zero Trust Network Access, mandating dynamic contextual evaluation across identity, device integrity, and telemetry. NIST SP 800-63B [9] further standardized password hygiene, brute-force rate limiting, and replay-resistant OTP lifecycles, while JWT (RFC 7519 [10]) and TOTP (RFC 6238 [11]) formalized portable token claims. Yet as Patel et al. [15] noted, static initial authentication leaves sessions exposed to post-login physical takeover unless paired with continuous behavioral monitoring.

In network intrusion detection, Sharafaldin et al. [2] introduced CICIDS2017 across 78+ CICFlowMeter features to evaluate volumetric DoS/DDoS, PortScan, Brute Force, XSS, SQL Injection, Bot, and Infiltration flows. Tree ensembles including Random Forests [7], Gradient Boosting Machines [5], and histogram-binned boosting [6] consistently outperform linear hyperplanes on imbalanced flow statistics, while Liu et al. [3] introduced Isolation Forest for linear-time unsupervised anomaly isolation. Lundberg and Lee [4] unified additive feature attributions via SHAP, and McMahan et al. [8] formulated FedAvg for decentralized weight averaging. Unlike disconnected IDS benchmarks or base cloud-MFA proposals (~92.4% accuracy, 6.8% FPR, ~85 ms latency), the present framework couples continuous behavioral scoring, network threat detection, HTTP 423 session locking, SHAP-aligned plain-English XAI logs, and hardened self-service OTP recovery within a verified full-stack codebase.

## III. Problem Statement

Five engineering and empirical limitations hinder existing authentication and intrusion systems:
1) Post-Login Verification Blindness: Point-in-time login and MFA checks grant unchecked access until token expiry even when terminal inactivity, IP shift, or anomalous operator kinematics occur.
2) Recovery & PIN Hygiene Weaknesses: Exposed default PINs, weak passwords, unthrottled OTP probes, and missing server-side challenge binding enable privilege escalation and replay.
3) Opaque AI & Binary-Only Reporting: Reporting aggregate binary attack scores obscures poor minority-class multi-class discrimination and leaves SOC operators without readable audit causes.
4) Feature Bottlenecks in Multi-Class NIDS: Aggressive RFE truncation (down to 15 features) strips fine-grained flag and inter-arrival signals required to separate modern adaptive attacks.
5) Simulation Conflation: Academic prototypes frequently present local FedAvg or synthetic cloud drills as live enterprise multi-cloud traffic.

## IV. Research Objectives

This research achieves six primary objectives verified in source code and empirical artifacts:
- Architect a 4-tier NIST SP 800-207 framework unifying Next.js 14.2, FastAPI 0.115, dual-stream AI, and Neon PostgreSQL/SQLite persistence.
- Harden authentication via 5-rule strong passwords, bcrypt hashing, verified-email gating, two-stage login MFA with a blank-by-default 6-digit Secure PIN, and Neon Auth Sign-In OTP PIN resets.
- Implement continuous DOM behavioral tracking coupled with server-side HTTP 423 inactivity locks.
- Audit the 500,000-flow CICIDS2017 Unified dataset for duplicates, label conflicts, and leakage.
- Contrast Phase I baseline models (HistGB, RF, Linear SVM) against Phase II Optuna-tuned boosting and soft-voting ensembles on identical leak-free partitions without touching test data during tuning.
- Persist SHAP-aligned plain-English XAI explanations, IST audit logs, and PDF statements while explicitly flagging simulated FedAvg, hybrid-cloud gateway, and untagged media modules.

## V. Proposed System

The proposed framework integrates four cohesive subsystems: (a) Hardened Identity & Recovery Layer combining Neon Auth OTP services, Same-Origin Next.js BFF proxies, HttpOnly cookies, and JTI-tracked sessions; (b) Continuous Telemetry & Isolation Forest Engine monitoring interaction dynamics during active sessions; (c) Dual-Phase 17-Class CICIDS2017 Network Threat Classifier with SHAP-aligned XAI explanations persisted to PostgreSQL; and (d) Administrator SOC Console supporting Live Threat Feed search, Threat Simulation execution, Policy CRUD, Active Session locking, Dataset Intelligence, and PDF User Activity Statement exports.

## VI. System Architecture

As illustrated in Fig. 1, Tier 1 runs Next.js 14 App Router (`37` page routes) and a client-side DOM telemetry tracker (`behaviorTracker.ts`). Tier 2 implements Next.js BFF routes and FastAPI PEP middleware enforcing CORS allowlists, 12 MB request size caps, CSP/HSTS/X-Frame-Options headers, Origin/Referer CSRF guards on cookie-mutating routes, persistent SQL rate-limit buckets, and JWT/JWKS verification (`HS256` local + `RS256/EdDSA` Neon JWKS). Tier 3 hosts the Trust/Risk Engine, Isolation Forest (`n_estimators=120`), 17-class CICIDS2017 classifier, Explainable AI mapper, and clearly tagged local simulation prototypes (Hybrid Cloud router and 4-partition FedAvg). Tier 4 persists state in Neon Cloud PostgreSQL (`psycopg3` pool with RFC 8484 Cloudflare/Google DoH DNS fallback) or automatic local SQLite fallback (`backend/zero_trust.db`) alongside serialized ML models (`backend/models/`).

![Fig. 2. Hybrid-cloud Zero Trust segmentation (Tier 1 Private Core vs. Tier 3 Public Cloud) with explicit local simulation boundaries.](diagrams/diag_7_hybrid_cloud_architecture.png)
*Fig. 2. Hybrid-cloud Zero Trust segmentation (Tier 1 Private Core vs. Tier 3 Public Cloud) with explicit local simulation boundaries.*

## VII. Proposed Methodology

User provisioning validates 5 mandatory password complexity rules on both React frontend and FastAPI Pydantic schemas before hashing with bcrypt (cost 12) and dispatching Neon Auth email verification. First-factor login (`/api/auth/login`) verifies credentials, confirmed email status, and contextual device/location baselines, minting a single-use `MFA_VERIFY` row in `mfa_challenges` (5-minute TTL, 5-attempt limit). Stage 2 (`/api/auth/login-mfa-complete`) atomically marks `consumed_at` upon verifying the user-chosen 6-digit Secure PIN.

As shown in Fig. 3, self-service Secure PIN reset reuses Neon Auth Sign-In OTP without external SMTP dependencies: requesting a reset triggers Neon Auth `/sign-in/email-otp`, `/api/auth/verify-secure-pin-otp` validates the OTP and binds a single-use `pin_reset_tokens` record to an HttpOnly `pin_reset_session` cookie, and `/reset-secure-pin` updates the bcrypt PIN hash while revoking all existing active JWT sessions.

![Fig. 3. Hardened onboarding, password recovery, and HttpOnly Neon Auth Sign-In OTP Secure PIN reset lifecycle.](diagrams/diag_6_user_auth_secure_pin.png)
*Fig. 3. Hardened onboarding, password recovery, and HttpOnly Neon Auth Sign-In OTP Secure PIN reset lifecycle.*

## VIII. Continuous Authentication Mechanism

During active sessions, `ContinuousAuthenticationOrchestrator` (`backend/continuous_auth.py`) and the client telemetry tracker periodically stream anonymized kinematic deltas—keystroke speed, keystroke variance, mouse velocity, pointer distance, click/scroll frequency, and idle duration—via `/api/continuous/events` and `/api/session/heartbeat` (zero raw keystroke text is captured).

Behavioral telemetry is combined with device fingerprint trust and geo-velocity checks to query the 120-tree `IsolationForest` detector (Fig. 4). Raw decision scores s_raw are normalized into an anomaly intensity A_IF = clip_{[0, 100]}((-s_raw - 0.35) * 200). When session inactivity exceeds threshold limits or anomalous behavior triggers server restriction, `user_sessions.session_status` transitions to `LOCKED`; subsequent API calls return HTTP 423 (`enforce_active_session`), invoking the modal unlock overlay requiring the owner's 6-digit Secure PIN via `/api/session/unlock`.

![Fig. 4. Continuous behavioral telemetry, Isolation Forest drift scoring, and server-side HTTP 423 inactivity lock enforcement.](diagrams/diag_3_continuous_behavioral_workflow.png)
*Fig. 4. Continuous behavioral telemetry, Isolation Forest drift scoring, and server-side HTTP 423 inactivity lock enforcement.*

## IX. Zero Trust Policy Decision and Enforcement

Dynamic Trust Score T in [0, 100] and Risk Score R in [0, 100] are formally computed in `backend/trust_risk_engine.py` (illustrated in Fig. 5):

  T = clip_[0,100](50 + min(20, 4*L_ok) + 0.2*T_dev + 0.2*B_cons + 15*I_pin + min(10, 1.5*d*I_{d>3}) + 7.5*I_ua + 7.5*I_loc - 0.35*A_IF - min(30, 10*F_fail))   (1)

  R = clip_[0,100](5 + 25*I_new_dev + 15*I_ua + 15*I_ip + 15*I_loc + min(20, 0.2*D_ks)*I_ks + min(20, 0.2*D_ms)*I_ms + min(35, 0.35*A_IF) + min(30, 10*F_fail) + min(15, 2*(idle/60))*I_{idle>300} + 15*I_vpn + 35*I_travel - 25*I_pin)   (2)

Statistical decision confidence C scales with |T - R| and signal count. In `SecurityEventPipeline` (Fig. 2 & Fig. 5), `DENY` triggers if R >= 80, impossible travel holds, or failed attempts >= 5 (terminating the session and raising an HTTP 401 alert); `CHALLENGE` triggers if R >= tau_env (where tau_private = 40 and tau_public = 60), on unrecognized devices, unverified MFA, or A_IF >= 50 (enforcing non-bypassable session restriction); otherwise `ALLOW` permits monitored execution.

![Fig. 5. CARTA quantitative Trust/Risk evaluation and zone-aware ALLOW / CHALLENGE / DENY policy resolution.](diagrams/diag_5_risk_policy_workflow.png)
*Fig. 5. CARTA quantitative Trust/Risk evaluation and zone-aware ALLOW / CHALLENGE / DENY policy resolution.*

## X. AI/ML-Based Risk Assessment

The AI risk engine combines two ML streams: (1) an unsupervised Isolation Forest (`n_estimators=120`, `contamination=0.1`) over 9 session behavioral features, failing secure (`risk_score=85.0`, `MODEL_UNAVAILABLE`) on any exception; and (2) a supervised 17-class CICIDS2017 classifier computing `attack_probability = 1 - P(BENIGN)`. Top SHAP-aligned behavioral contributions across 9 dimensions are derived by `explainable_ai.py` and persisted with plain-English explanations into `xai_decision_records` (formatted in `Asia/Kolkata` IST). Algorithm 1 formalizes the runtime enforcement loop:

Algorithm 1: Adaptive Continuous Verification & Enforcement
Input: Action context ctx, telemetry x_beh, optional flow x_net, zone z
1. Verify JWT/JTI & user_sessions.status (abort HTTP 423 if LOCKED, 401 if REVOKED).
2. A_IF <- IsolationForest(x_beh)  [or 85.0 fail-secure].
3. If x_net provided: p_atk <- 1 - P_clf(BENIGN | Prep(x_net)); A_IF <- max(A_IF, 100*p_atk).
4. Compute Trust T via (1), Risk R via (2), Confidence C, and top-4 XAI weights.
5. tau <- (40 if z=='private' else 60).
6. If R >= 80 or imp_travel or fail >= 5: decision <- DENY; revoke session.
7. Else if R >= tau or new_dev or A_IF >= 50: decision <- CHALLENGE; restrict session.
8. Else: decision <- ALLOW.
9. Commit xai_decision_records, gateway_requests(is_simulation), and audit_logs.

![Fig. 6. Two-stage Zero Trust login and PIN enrollment challenge workflow preventing unverified access.](diagrams/diag_2_zt_auth_workflow.png)
*Fig. 6. Two-stage Zero Trust login and PIN enrollment challenge workflow preventing unverified access.*

## XI. Dataset Description

Experiments evaluate `CICIDS2017 (Cleaned / Unified Multi-Class Dataset)` stored at `data/raw/CICIDS2017/CICIDS2017.csv` (270,472,961 bytes; SHA-256 checksum `0e1a2240c7ed8f41ee6afaafb5239031cc26db7c27f6c7412ece1e8b44312800`). Table I documents the complete 500,000-flow distribution across 78 numeric CICFlowMeter statistics and 17 classes: `BENIGN` (261,278; 52.26%), 12 original UNB CICIDS2017 attack categories (92,286; 18.46%), and 4 extended 2026 variants (`DDoS-HTTP3-RapidReset-2026`, `DDoS-Adaptive-AI-2026`, `Infiltration-AI-StealthC2-2026`, `WebAttack-AI-PromptInjection-2026`; 146,436; 29.29%). Comprehensive audits confirmed 0 exact duplicates, 0 feature-identical conflicting labels, 0 missing values, and 0 infinite values. Class imbalance ranges up to 87.06:1 (`BENIGN` vs `Heartbleed`). `ml_dataset_pipeline.py` detected 8 zero-variance columns (e.g., `Bwd PSH Flags`, bulk averages) and observed 189,151 rows where `Fwd Header Length` differed from `Fwd Header Length.1`.

**TABLE I. CICIDS2017 UNIFIED 17-CLASS DATASET PROVENANCE & INTEGRITY AUDIT (500,000 FLOWS)**

| Category Group | Class Count | Flows | Share (%) | Audit / Provenance |
|---|---|---|---|---|
| BENIGN Baseline | 1 | 261,278 | 52.26% | Original UNB Normal Traffic |
| Original CICIDS2017 Attacks | 12 | 92,286 | 18.46% | DoS/DDoS, PortScan, Bot, Web, Heartbleed, Infilt. |
| Extended-2026 Variants | 4 | 146,436 | 29.29% | HTTP3-RR, Adapt-AI-DDoS, StealthC2, PromptInj |
| Total Unified Dataset | 17 | 500,000 | 100.00% | 0 Duplicates, 0 Conflicts, 0 Missing/Inf |

![Fig. 7. 17-class flow distribution distinguishing BENIGN, 12 original UNB CICIDS2017 attacks, and 4 extended-2026 categories.](diagrams/res_1_dataset_summary.png)
*Fig. 7. 17-class flow distribution distinguishing BENIGN, 12 original UNB CICIDS2017 attacks, and 4 extended-2026 categories.*

## XII. Experimental Setup

All Phase I and Phase II experiments executed on identical stratified splits: Train = 350,000 (70%), Validation = 75,000 (15%), and Untouched Test = 75,000 (15%, seed=42), verified to have 0 cross-split feature hash overlap. Preprocessing (median `SimpleImputer`, zero-variance mask, `StandardScaler`, `PCA`, `RFE`, and `LabelEncoder`) was fitted exclusively on `X_train`.

Phase I (Report1 Baseline, `Fig. 8`): StandardScaler + 10-component PCA (70.03% explained variance) + 15-feature RFE trained `HistGradientBoostingClassifier` (max_iter=150, lr=0.08, max_depth=10), `RandomForestClassifier` (80 trees, max_depth=18), and `Linear SVM` (`SGDClassifier` modified_huber).
Phase II (Codebase Optimization): Retained all 70 non-zero-variance base features plus 12 deterministic row-wise kinematic ratios (82 features: byte/packet directional ratios, byte/packet rates, SYN/ACK and PSH ratios, packet length CV, initial window ratio, header delta, active/idle ratio, IAT range, forward packet range). Optuna (`TPESampler(seed=42)`) tuned hyperparameters strictly on a 45k train -> 25k validation slice across HistGradientBoosting, Random Forest, XGBoost 3.5.0, LightGBM 4.7.0, and CatBoost 1.2.10, followed by full 350k-row training of all 7 candidate models and validation-weighted soft-voting ensembles. Model selection used `val.csv` only; `test.csv` was evaluated once.

![Fig. 8. Dual-phase leak-free ML preprocessing, Optuna tuning, CV auditing, and FastAPI deployment pipeline.](diagrams/diag_4_ml_training_pipeline.png)
*Fig. 8. Dual-phase leak-free ML preprocessing, Optuna tuning, CV auditing, and FastAPI deployment pipeline.*

## XIII. Performance Evaluation

Table II reports exact untouched 75,000-flow test results across Phase I (`Report1`) and Phase II, strictly separating 17-class discrimination from binary Benign-vs-Attack detection. In Phase I (RFE-15), `HistGradientBoosting` achieved 92.36% 17-class accuracy (88.90% macro F1, 0.9965 OvR ROC-AUC) and 99.97% binary accuracy (20 FP, 0 FN), while `Linear SVM` scored 49.92%.

In Phase II (82 engineered features + Optuna), every tested model exceeded 95% 17-class test accuracy (Fig. 9). Selected strictly via `val.csv`, the `XGBoost + LightGBM + CatBoost Soft-Voting` ensemble (equal weights `[0.333, 0.333, 0.333]`) achieved 96.72% 17-class test accuracy, 96.70% weighted F1, 95.42% macro F1 (+6.52% over Phase I), 0.9991 OvR ROC-AUC, and 100.00% binary Benign-vs-Attack detection (TP = 35,808, TN = 39,192, FP = 0, FN = 0; Fig. 10) at 0.2651 ms/flow test batch latency. Table III lists per-class metrics across all 17 categories.

**TABLE II. DUAL-PHASE MULTI-CLASS & BINARY BENCHMARK ON UNTOUCHED 75,000-FLOW TEST SPLIT**

| Phase / Classifier | Feats | Train% | Val% | Test% | W-F1% | M-F1% | BinAcc% | FPR% | Lat(ms) |
|---|---|---|---|---|---|---|---|---|---|
| I: Linear SVM (SGD) | 15 | 49.70 | 49.82 | 49.92 | 53.53 | 31.83 | 78.17 | 37.49 | 0.0005 |
| I: Random Forest | 15 | 96.56 | 92.28 | 92.53 | 92.13 | 88.57 | 99.94 | 0.06 | 0.0096 |
| I: HistGB (Report1 Best) | 15 | 93.62 | 92.41 | 92.36 | 92.35 | 88.90 | 99.97 | 0.05 | 0.1360 |
| II: Random Forest | 82 | 98.92 | 95.14 | 95.27 | 95.09 | 93.12 | 99.94 | 0.00 | 0.0127 |
| II: CatBoost (Optuna) | 82 | 96.44 | 95.90 | 95.79 | 95.80 | 94.15 | 99.98 | 0.03 | 0.0069 |
| II: HistGB (Optuna) | 82 | 98.13 | 96.43 | 96.53 | 96.55 | 95.25 | 100.00 | 0.00 | 0.2102 |
| II: XGBoost (Optuna) | 82 | 99.98 | 96.56 | 96.57 | 96.54 | 95.12 | 100.00 | 0.00 | 0.0320 |
| II: XGB + RF Ensemble | 82 | 99.98 | 96.54 | 96.58 | 96.54 | 95.13 | 100.00 | 0.00 | 0.0483 |
| II: LightGBM (Optuna) | 82 | 100.00 | 96.61 | 96.72 | 96.69 | 95.33 | 100.00 | 0.00 | 0.2083 |
| II: XGB+LGB+Cat (Winner) | 82 | 99.98 | 96.67 | 96.72 | 96.70 | 95.42 | 100.00 | 0.00 | 0.2651 |

![Fig. 9. 17-class Test Accuracy and Macro F1 progression from Phase I (RFE-15) to Phase II (82 engineered features + Optuna).](diagrams/res_2_dual_phase_model_comparison.png)
*Fig. 9. 17-class Test Accuracy and Macro F1 progression from Phase I (RFE-15) to Phase II (82 engineered features + Optuna).*

## XIV. Results and Discussion

Comparing Phase I against Phase II exposes three critical insights: (1) Eliminating RFE-15's 80% feature compression restored fine TCP flag counts (`RST`, `CWE`, `Fwd URG`, `ECE`), minimum segment size, and domain ratios (`Eng_PSH_Per_Pkt`), driving huge F1 gains on confused web and adaptive attacks (Fig. 11: `DDoS-Adaptive-AI-2026` 56.88% -> 84.11%; `WebAttack-AI-PromptInjection-2026` 40.44% -> 67.93%; `Web Attack - Brute Force` 73.50% -> 91.91%; `XSS` 73.70% -> 91.59%).
(2) A Destination Port ablation (`120k -> 75k val`) scored 95.99% without `Destination Port` vs 95.97% with it, proving decisions rely primarily on flow kinematics under random stratified splits; however, Stratified 3-Fold CV (`95.68% +/- 0.05%`) vs. Port-Bucket `GroupKFold` (`82.83% +/- 13.13%`, Macro F1 `39.37%`) demonstrates that withholding entire common service ports (e.g., port 80 HTTP) still challenges out-of-distribution generalization.
(3) Relative to published Base Paper baselines (92.4% accuracy, 84.1% recall, 6.8% FPR, 85 ms latency), the Phase II ensemble improves accuracy (+4.32 pts), recall (+12.62 pts), benign FPR (-6.80 pts), and per-flow inference speed (>300x faster batch throughput).

![Fig. 10. Binary Benign-vs-Attack confusion matrices: Phase I HistGB (FP=20, FN=0) vs. Phase II Soft-Voting Ensemble (FP=0, FN=0).](diagrams/res_3_binary_confusion_comparison.png)
*Fig. 10. Binary Benign-vs-Attack confusion matrices: Phase I HistGB (FP=20, FN=0) vs. Phase II Soft-Voting Ensemble (FP=0, FN=0).*

**TABLE III. PHASE II WINNING ENSEMBLE PER-CLASS TEST METRICS (ALL 17 CLASSES, 75,000 FLOWS)**

| Traffic / Attack Class | Prec (%) | Rec (%) | F1 (%) | Support |
|---|---|---|---|---|
| BENIGN | 100.00 | 100.00 | 100.00 | 39,192 |
| Bot | 99.80 | 100.00 | 99.90 | 491 |
| DDoS | 99.97 | 100.00 | 99.98 | 3,144 |
| DDoS-Adaptive-AI-2026 | 84.12 | 84.11 | 84.11 | 5,027 |
| DDoS-HTTP3-RapidReset-2026 | 93.41 | 93.70 | 93.55 | 6,172 |
| DoS GoldenEye | 100.00 | 99.85 | 99.92 | 666 |
| DoS Hulk | 99.92 | 100.00 | 99.96 | 5,313 |
| DoS Slowhttptest | 99.82 | 99.82 | 99.82 | 566 |
| DoS slowloris | 99.83 | 99.83 | 99.83 | 572 |
| Heartbleed | 100.00 | 100.00 | 100.00 | 450 |
| Infiltration | 100.00 | 100.00 | 100.00 | 451 |
| Infiltration-AI-StealthC2-2026 | 92.75 | 94.71 | 93.72 | 5,027 |
| PortScan | 100.00 | 99.97 | 99.99 | 3,794 |
| Web Attack - Brute Force | 91.91 | 91.91 | 91.91 | 482 |
| Web Attack - Sql Injection | 100.00 | 100.00 | 100.00 | 450 |
| Web Attack - XSS | 91.59 | 91.59 | 91.59 | 464 |
| WebAttack-AI-PromptInjection-2026 | 69.59 | 66.34 | 67.93 | 2,739 |

![Fig. 11. Per-class test F1 gains on the 6 most challenging web and extended-2026 attack categories.](diagrams/res_4_per_class_f1_progression.png)
*Fig. 11. Per-class test F1 gains on the 6 most challenging web and extended-2026 attack categories.*

## XV. Security Analysis

The implemented codebase enforces defense-in-depth verification validated by pytest security suites and live Playwright E2E checks: (a) MFA & Reset Replay Defense via atomic `consumed_at IS NULL` updates on `mfa_challenges` and single-use `pin_reset_tokens` bound to `HttpOnly` cookies; (b) Fail-Closed RBAC separating operator JWTs from signed admin cookies and blocking cross-role `/api/admin/*` calls (HTTP 401/403); (c) CSRF Origin/Referer validation, CSP/HSTS headers, 12 MB request size cap, and SQL-backed rate limiting (`rate_limit_buckets`); (d) HTTP 423 session lock resistance preventing localStorage bypasses; and (e) Fail-Secure AI degradation returning `risk_score = 85.0` when ML artifacts are unavailable.

## XVI. Limitations

In accordance with strict IEEE scientific reporting, five concrete limitations are acknowledged:
1) Scoped Local Simulation Prototypes: `HybridCloudService` zone routing and Admin Threat Simulations tag all events with `is_simulation=true` rather than operating live multi-VPC Envoy/Kubernetes proxies; `FederatedLearningService` simulates 4 local data partitions (30%/28%/22%/20%) using `RBFSampler` + `SGDClassifier` FedAvg without Differential Privacy (`differential_privacy_enabled=False`) or real network TLS.
2) Unconfigured Media Classification Dataset: `ImageClassifierService` extracts Pillow dimensions and Shannon entropy while honestly reporting `Evaluation dataset unavailable` rather than fabricating labels.
3) Unlabeled Live Behavioral Ground Truth: Client mouse/keystroke dynamics rely on unsupervised `IsolationForest` trained on calibrated kinematic distributions; labeled live behavioral accuracy metrics are intentionally reported as unavailable.
4) Out-of-Port Shift & Hard Extended Classes: Port-Bucket `GroupKFold` drops to 82.83% mean accuracy when entire service ports vanish from training, and `WebAttack-AI-PromptInjection-2026` reaches 67.93% F1 due to flow-statistical overlap with `DDoS-Adaptive-AI-2026`.
5) Upstream Neon DNS Sensitivity: Rare upstream OS DNS failures require Cloudflare/Google DoH fallback.

## XVII. Future Enhancements

Future engineering work will target six prioritized extensions: (1) deploying cross-silo federated training with Differential Privacy (DP-SGD) and secure multiparty aggregation; (2) connecting the FastAPI PEP to live Kubernetes / Envoy `ext_authz` sidecars with mTLS workload identities; (3) curating a licensed cybersecurity image corpus to train `ImageClassifierService`; (4) offering optional hardware FIDO2/WebAuthn co-factors alongside the 6-digit Secure PIN; (5) adding L7 payload inspection or temporal sequence features to separate prompt-injection flows; and (6) collecting consented multi-session user behavioral benchmarks.

## XVIII. Conclusion

This research presented the end-to-end architecture, implementation, and dual-phase empirical evaluation of the Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security. By unifying NIST SP 800-207 PEP/PDP mediation, Neon Auth OTP self-service recovery, 6-digit Secure PIN factors, server-enforced HTTP 423 inactivity locks, and SHAP-aligned audit logging, the platform closes post-login identity exposure gaps. Empirically, advancing from the Phase I RFE-15 HistGradientBoosting baseline (92.36% 17-class test accuracy) to a leak-free 82-feature Optuna-tuned XGBoost + LightGBM + CatBoost Soft-Voting ensemble lifted untouched test performance to 96.72% multi-class accuracy (95.42% macro F1, 0.9991 OvR ROC-AUC) and 100.00% binary attack detection (0 FP, 0 FN), verified across pytest suites, live FastAPI contracts, and Next.js production compilation.

## References

[1] S. Rose, O. Borchert, S. Mitchell, and S. Connelly, "Zero Trust Architecture," National Institute of Standards and Technology (NIST), Gaithersburg, MD, USA, NIST SP 800-207, Aug. 2020, doi: 10.6028/NIST.SP.800-207.

[2] I. Sharafaldin, A. H. Lashkari, and A. A. Ghorbani, "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization," in Proc. 4th Int. Conf. Inf. Syst. Secur. Privacy (ICISSP), Jan. 2018, pp. 108-116, doi: 10.5220/0006639801080116.

[3] F. T. Liu, K. M. Ting, and Z.-H. Zhou, "Isolation Forest," in Proc. 8th IEEE Int. Conf. Data Mining (ICDM), Dec. 2008, pp. 413-422, doi: 10.1109/ICDM.2008.17.

[4] S. M. Lundberg and S.-I. Lee, "A Unified Approach to Interpreting Model Predictions," in Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 30, 2017, pp. 4765-4774.

[5] J. H. Friedman, "Greedy Function Approximation: A Gradient Boosting Machine," Ann. Statist., vol. 29, no. 5, pp. 1189-1232, Oct. 2001.

[6] G. Ke et al., "LightGBM: A Highly Efficient Gradient Boosting Decision Tree," in Adv. Neural Inf. Process. Syst. (NeurIPS), vol. 30, 2017, pp. 3146-3154.

[7] L. Breiman, "Random Forests," Mach. Learn., vol. 45, no. 1, pp. 5-32, Oct. 2001.

[8] B. McMahan, E. Moore, D. Ramage, S. Hampson, and B. A. y Arcas, "Communication-Efficient Learning of Deep Networks from Decentralized Data," in Proc. 20th Int. Conf. Artif. Intell. Statist. (AISTATS), vol. 54, Apr. 2017, pp. 1273-1282.

[9] P. A. Grassi, M. E. Garcia, and J. L. Fenton, "Digital Identity Guidelines: Authentication and Lifecycle Management," NIST SP 800-63B, Jun. 2017.

[10] M. Jones, J. Bradley, and N. Sakimura, "JSON Web Token (JWT)," IETF RFC 7519, May 2015.

[11] D. M'Raihi, S. Machani, M. Pei, and J. Rydell, "TOTP: Time-Based One-Time Password Algorithm," IETF RFC 6238, May 2011.

[12] I. Guyon, J. Weston, S. Barnhill, and V. Vapnik, "Gene Selection for Cancer Classification Using Support Vector Machines," Mach. Learn., vol. 46, nos. 1-3, pp. 389-422, Jan. 2002.

[13] J. Kindervag, "No More Chewy Centers: Introducing the Zero Trust Model of Information Security," Forrester Research, Sep. 2010.

[14] N. MacDonald and F. Lawson, "Designing a Continuous Adaptive Risk and Trust Assessment (CARTA) Strategic Approach," Gartner Research, 2017.

[15] V. M. Patel, R. Chellappa, D. Chandra, and B. Barbello, "Continuous User Authentication on Mobile Devices: Recent Progress and Remaining Challenges," IEEE Signal Process. Mag., vol. 33, no. 4, pp. 49-61, Jul. 2016.
