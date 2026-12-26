# Dataset Documentation

## 1. Dataset Provenance & Integrity Verification

All network intrusion experiments use **`CICIDS2017 (Cleaned / Unified Multi-Class Dataset)`** stored locally at:
- **Path:** `data/raw/CICIDS2017/CICIDS2017.csv`
- **File Size:** `270,472,961` bytes
- **SHA-256 Checksum:** `0e1a2240c7ed8f41ee6afaafb5239031cc26db7c27f6c7412ece1e8b44312800`
- **Total Records:** `500,000` labeled network flows (`78` numeric CICFlowMeter statistics + `1` target `Label` column; `0` missing/NaN values, `0` infinite values, `0` exact row duplicates, `0` feature-identical conflicting labels).

![17-Class Dataset Flow Distribution](diagrams/res_1_dataset_summary.png)

> **Honesty Note on Class Composition:**  
> `52.26%` (`261,278`) rows represent original UNB CICIDS2017 `BENIGN` traffic, `18.46%` (`92,286`) span 12 original UNB CICIDS2017 attack families, and `29.29%` (`146,436`) represent 4 clearly separated extended-2026 threat categories (`DDoS-HTTP3-RapidReset-2026`, `DDoS-Adaptive-AI-2026`, `Infiltration-AI-StealthC2-2026`, `WebAttack-AI-PromptInjection-2026`). Legacy references in early Markdown drafts mentioning `4,199` rows or renaming the entire benchmark `CICIDS2026` have been superseded.

---

## 2. Exact 17-Class Distribution & Untouched Test Support

| # | Class Name | Category Origin | Total Rows (500k) | Test Rows (75k) | Phase II Ensemble F1 |
|---:|---|---|---:|---:|---:|
| 1 | `BENIGN` | Original UNB CICIDS2017 | 261,278 (52.26%) | 39,192 | 100.00% |
| 2 | `DDoS-HTTP3-RapidReset-2026` | Extended 2026 Variant | 41,148 (8.23%) | 6,172 | 93.55% |
| 3 | `DoS Hulk` | Original UNB CICIDS2017 | 35,417 (7.08%) | 5,313 | 99.96% |
| 4 | `Infiltration-AI-StealthC2-2026` | Extended 2026 Variant | 33,516 (6.70%) | 5,027 | 93.72% |
| 5 | `DDoS-Adaptive-AI-2026` | Extended 2026 Variant | 33,516 (6.70%) | 5,027 | 84.11% |
| 6 | `PortScan` | Original UNB CICIDS2017 | 25,296 (5.06%) | 3,794 | 99.99% |
| 7 | `DDoS` | Original UNB CICIDS2017 | 20,961 (4.19%) | 3,144 | 99.98% |
| 8 | `WebAttack-AI-PromptInjection-2026` | Extended 2026 Variant | 18,256 (3.65%) | 2,739 | 67.93% |
| 9 | `DoS GoldenEye` | Original UNB CICIDS2017 | 4,442 (0.89%) | 666 | 99.92% |
| 10 | `DoS slowloris` | Original UNB CICIDS2017 | 3,813 (0.76%) | 572 | 99.83% |
| 11 | `DoS Slowhttptest` | Original UNB CICIDS2017 | 3,771 (0.75%) | 566 | 99.82% |
| 12 | `Bot` | Original UNB CICIDS2017 | 3,275 (0.66%) | 491 | 99.90% |
| 13 | `Web Attack - Brute Force` | Original UNB CICIDS2017 | 3,211 (0.64%) | 482 | 91.91% |
| 14 | `Web Attack - XSS` | Original UNB CICIDS2017 | 3,091 (0.62%) | 464 | 91.59% |
| 15 | `Infiltration` | Original UNB CICIDS2017 | 3,010 (0.60%) | 451 | 100.00% |
| 16 | `Web Attack - Sql Injection` | Original UNB CICIDS2017 | 3,002 (0.60%) | 450 | 100.00% |
| 17 | `Heartbleed` | Original UNB CICIDS2017 | 3,001 (0.60%) | 450 | 100.00% |

---

## 3. Structural Audits & Partitioning Artifacts

- **Partitioning Policy:** Exact stratified split stored under `data/processed/` (`train.csv` = `350,000`, `val.csv` = `75,000`, `test.csv` = `75,000`, `random_state=42`).
- **Imbalance Profile:** Maximum class ratio between `BENIGN` (`261,278`) and `Heartbleed` (`3,001`) is **87.06 : 1**; Phase II handled this via sample weights (`balanced`) rather than leaking synthetic oversampling into validation or test splits.
- **Duplicate Header Observation:** `Fwd Header Length` and `Fwd Header Length.1` match header names structurally but differ numerically on `189,151` rows; both non-zero columns are retained intact inside the clean feature pipeline (`ml_dataset_pipeline.py`).
- **Unlabeled Live Behavioral Data:** Mouse/keystroke events collected at runtime by `behaviorTracker.ts` do not carry adversarial labels, so the framework reports `Behavioral Accuracy = Unavailable (unsupervised IsolationForest)` instead of fabricating precision/recall on unlabeled live user telemetry.
