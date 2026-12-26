# AI & Machine Learning Documentation

This document consolidates both phases of AI/ML engineering recorded across the Phase I Major Project Report (`Adaptive_Zero_Trust_AI_Project_Report.pdf`) and the verified Phase II production codebase (`backend/ml_dataset_pipeline.py`, `backend/ml_base_paper_models.py`, `backend/ml_model_training.py`, `backend/continuous_auth.py`, `backend/explainable_ai.py`, `backend/federated_learning.py`, `backend/image_classifier.py`).

---

## 1. Dual-Stream Production AI Architecture

| Stream | Model / Artifact | Input Vector | Primary Role | Fail-Secure Fallback |
|---|---|---|---|---|
| **Behavioral Drift** | `IsolationForest` (`n_estimators=120`, `contamination=0.1`, `backend/models/isolation_forest.joblib`) | 9 session behavioral features (typing speed/var, mouse speed/dist, click/scroll freq, device trust, geo-velocity, idle mins) | Unsupervised active-session anomaly detection (`A_IF in [0, 100]`) | Returns `risk_score=85.0`, status `MODEL_UNAVAILABLE` |
| **Network Intrusion** | `XGBoost + LightGBM + CatBoost Soft-Voting Ensemble` (`backend/models/best_model.joblib`) + `feature_pipeline.joblib` | 70 non-zero-variance CICFlowMeter features + 12 deterministic kinematic ratios (`82` total) | 17-class threat categorization + `attack_probability = 1 - P(BENIGN)` | Falls back to behavior-only Zero Trust risk scoring with error audit flag |

---

## 2. Phase I vs. Phase II Experimental Comparison (Untouched 75,000-Flow Test Split)

![Dual-Phase Model Progression](diagrams/res_2_dual_phase_model_comparison.png)

All models across both phases were evaluated on the **exact same stratified partitions** (`350,000` Train / `75,000` Val / `75,000` Untouched Test, `seed=42`). Hyperparameter selection and soft-voting weight checks observed **`val.csv` only**; `test.csv` was touched once for final reporting.

| Phase | Classifier | Features | Train Acc | Val Acc | Test Acc | Weighted F1 | Macro F1 | OvR ROC-AUC | Binary Attack Acc | Benign FPR | Test Batch Latency |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Phase I** | Linear SVM (`SGDClassifier`) | 15 (`RFE+PCA10`) | 49.70% | 49.82% | **49.92%** | 53.53% | 31.83% | 0.8669 | 78.17% | 37.49% | 0.0005 ms |
| **Phase I** | Random Forest (`80 trees`) | 15 (`RFE+PCA10`) | 96.56% | 92.28% | **92.53%** | 92.13% | 88.57% | 0.9960 | 99.94% | 0.06% | 0.0096 ms |
| **Phase I** | **HistGradientBoosting (Report1 Best)** | 15 (`RFE+PCA10`) | 93.62% | 92.41% | **92.36%** | 92.35% | 88.90% | 0.9965 | **99.97%** | 0.05% | 0.1360 ms |
| **Phase II** | Random Forest (Optuna) | 82 | 98.92% | 95.14% | **95.27%** | 95.09% | 93.12% | 0.9977 | 99.94% | 0.00% | 0.0127 ms |
| **Phase II** | CatBoost (Optuna `1.2.10`) | 82 | 96.44% | 95.90% | **95.79%** | 95.80% | 94.15% | 0.9985 | 99.98% | 0.03% | 0.0069 ms |
| **Phase II** | HistGradientBoosting (Optuna) | 82 | 98.13% | 96.43% | **96.53%** | 96.55% | 95.25% | 0.9990 | **100.00%** | 0.00% | 0.2102 ms |
| **Phase II** | XGBoost (Optuna `3.5.0`) | 82 | 99.98% | 96.56% | **96.57%** | 96.54% | 95.12% | 0.9989 | **100.00%** | 0.00% | 0.0320 ms |
| **Phase II** | XGBoost + Random Forest | 82 | 99.98% | 96.54% | **96.58%** | 96.54% | 95.13% | 0.9989 | **100.00%** | 0.00% | 0.0483 ms |
| **Phase II** | LightGBM (Optuna `4.7.0`) | 82 | 100.00% | 96.61% | **96.72%** | 96.69% | 95.33% | 0.9990 | **100.00%** | 0.00% | 0.2083 ms |
| **Phase II** | **XGB + LGB + Cat Soft-Voting (Winner)** | **82** | 99.98% | **96.67%** | **96.72%** | **96.70%** | **95.42%** | **0.9991** | **100.00%** | **0.00%** | 0.2651 ms |

![Binary Confusion Matrices](diagrams/res_3_binary_confusion_comparison.png)

- **Binary Attack Improvement:** Eliminated all `20` Benign False Positives present in Phase I (`TP=35,808, TN=39,192, FP=0, FN=0`).
- **Published Base Paper Comparison:** Against the reference cloud-MFA IDS baseline (`92.4%` accuracy, `84.1%` recall, `6.8%` FPR, `85 ms` inference), the Phase II Soft-Voting ensemble improves multi-class accuracy by `+4.32 pts`, recall (`96.72%`) by `+12.62 pts`, reduces benign FPR by `6.80 pts` (`0.00%`), and runs `>300x` faster in batch flow scoring.

---

## 3. Feature Engineering & Leakage Audits (Phase II)

- **8 Zero-Variance Dropped Columns:** `Bwd PSH Flags`, `Bwd URG Flags`, `Fwd Avg Bytes/Bulk`, `Fwd Avg Packets/Bulk`, `Fwd Avg Bulk Rate`, `Bwd Avg Bytes/Bulk`, `Bwd Avg Packets/Bulk`, `Bwd Avg Bulk Rate`.
- **12 Engineered Kinematic Flow Ratios (`Eng_*`):** `Eng_Fwd_Bwd_Byte_Ratio`, `Eng_Fwd_Bwd_Pkt_Ratio`, `Eng_Flow_Bytes_Per_Sec`, `Eng_Flow_Pkts_Per_Sec`, `Eng_SYN_ACK_Ratio`, `Eng_PSH_Per_Pkt`, `Eng_Pkt_Len_CV`, `Eng_Init_Win_Ratio`, `Eng_Header_Diff_Abs`, `Eng_Active_Idle_Ratio`, `Eng_IAT_Range`, `Eng_Fwd_Pkt_Range`.
- **Leakage Verification:**
  - Exact MD5 row-feature overlap across `train`, `val`, and `test`: **`0` collisions**.
  - **Destination Port Ablation (`120k -> 75k val`):** `95.97%` (with `Destination Port`) vs **`95.99%`** (without `Destination Port`), proving intra-split classifications are driven by flow kinematics rather than port shortcuts.
  - **Cross-Validation & Port-Shift Generalization:** Stratified 3-Fold CV = `95.68% ± 0.05%`; In-Fold SMOTE CV = `95.67% ± 0.13%`; Port-Bucket `GroupKFold` = `82.83% ± 13.13%` (Macro F1 `39.37%`), candidly exposing accuracy sensitivity when entire service ports (e.g., Port 80 HTTP) are withheld from training.

![Per-Class F1 Gains](diagrams/res_4_per_class_f1_progression.png)

---

## 4. Explainable AI (`backend/explainable_ai.py`), Federated Learning & Image Interface

- **Explainable AI (SHAP-Aligned):** Computes normalized attribution weights across 9 behavioral/contextual inputs, stores structured weights plus plain-English narratives (no raw JSON exposed to PDF statements) in `xai_decision_records`.
- **Federated Learning (`backend/federated_learning.py`):** Simulates decentralized training across `4` fixed local data slices (`30%`, `28%`, `22%`, `20%`) using `RBFSampler` + `SGDClassifier` parameter averaging (`FedAvg`). Differential Privacy is **off** (`differential_privacy_enabled=False`) and clearly reported as a local prototype.
- **Image Security Classifier (`backend/image_classifier.py`):** Performs Pillow image verification, resolution measurement, and Shannon entropy telemetry; returns `Evaluation dataset unavailable` rather than fabricating security labels because no licensed malware-image corpus is bundled.
