# IEEE Experimental Benchmark Report: Adaptive Zero Trust-AI Framework (CICIDS2017 Unified)

**Evaluation Timestamp (UTC):** `2026-12-26T13:15:48.798123+00:00`
**Dataset:** `CICIDS2017 (Cleaned / Unified Multi-Class Dataset)` (`data/raw/CICIDS2017/CICIDS2017.csv`, SHA-256: `0e1a2240c7ed8f41ee6afaafb5239031cc26db7c27f6c7412ece1e8b44312800`)
**Partitions:** Train `350,000` / Val `75,000` / Test `75,000` (Identical stratified splits; 0 cross-split hash overlap).
**Winning Model (Selected Strictly via Validation):** **XGBoost + LightGBM + CatBoost Soft-Voting**

## 1. Dataset Quality & Leakage Audit
- Exact Duplicate Rows: `0`
- Conflicting-Label Feature Vectors: `0`
- Missing / Infinite Values: `0` / `0`
- Zero-Variance Columns Dropped on Train (`8`): `Bwd PSH Flags, Bwd URG Flags, Fwd Avg Bytes/Bulk, Fwd Avg Packets/Bulk, Fwd Avg Bulk Rate, Bwd Avg Bytes/Bulk, Bwd Avg Packets/Bulk, Bwd Avg Bulk Rate`
- Domain Kinematic Ratio Features Added (`12`): `82` active features total.
- Original CICIDS2017 Categories: BENIGN + 12 legacy UNB attack types (distinctly separated from 4 extended `-2026` variants).

## 2. Complete 7-Model & Ensemble Comparison (Untouched 75,000 Test Flows)
| Model | Train Acc | Val Acc | Test Acc | Weighted F1 | Macro F1 | OvR AUC | Binary Acc | Binary Recall | FPR | Train (s) | Latency (ms/flow) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| HistGradientBoosting | 98.13% | 96.43% | **96.53%** | 96.55% | 95.25% | 0.9991 | 100.0% | 100.0% | 0.0% | 327.83 | 0.2102 |
| Random Forest | 98.92% | 95.14% | **95.27%** | 95.09% | 93.12% | 0.998 | 99.94% | 99.88% | 0.0% | 410.78 | 0.0127 |
| XGBoost | 99.98% | 96.56% | **96.57%** | 96.54% | 95.12% | 0.9991 | 100.0% | 100.0% | 0.0% | 449.04 | 0.032 |
| LightGBM | 100.0% | 96.61% | **96.72%** | 96.69% | 95.33% | 0.9991 | 100.0% | 100.0% | 0.0% | 320.06 | 0.2083 |
| CatBoost | 96.44% | 95.9% | **95.79%** | 95.8% | 94.15% | 0.9988 | 99.98% | 100.0% | 0.03% | 3770.54 | 0.0069 |
| XGBoost + Random Forest | 99.98% | 96.54% | **96.58%** | 96.54% | 95.13% | 0.999 | 100.0% | 100.0% | 0.0% | 863.55 | 0.0483 |
| XGBoost + LightGBM + CatBoost Soft-Voting | 99.98% | 96.67% | **96.72%** | 96.7% | 95.42% | 0.9991 | 100.0% | 100.0% | 0.0% | 4559.72 | 0.2651 |

## 3. Per-Class Held-Out Test Metrics (Winning Soft-Voting Ensemble)
| Class Label | Precision (%) | Recall (%) | F1-Score (%) | Support |
|---|---:|---:|---:|---:|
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

## 4. Cross-Validation & Methodological Boundaries
- **Stratified 3-Fold CV (60k train subset):** `95.68% ± 0.05%`
- **In-Fold SMOTE 3-Fold CV:** `95.67% ± 0.13%`
- **Group-Aware (Port-Bucket Grouped) 3-Fold CV:** `82.83% ± 13.13%` (Macro F1 `39.37%`) — quantifies service-port shift when entire ports such as HTTP port 80 are isolated from training folds.
- **Transparent Scope Note:** Research target >95% is genuinely achieved on the held-out stratified test split (**96.72%**). Group-aware unseen-port generalization remains an explicit research challenge.