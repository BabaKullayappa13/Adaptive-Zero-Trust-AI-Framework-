# CICIDS2017 Unified Multi-Class Dataset Documentation

## 1. Dataset Overview
This project uses the uploaded cleaned/unified **`CICIDS2017.csv`** dataset stored at `data/raw/CICIDS2017/CICIDS2017.csv`.

- **Dataset Classification:** Cleaned / Unified Multi-Class Network Flow Dataset (not claimed as raw unmodified UNB PCAP captures because 4 extended `-2026` labels are included alongside original CICIDS2017 categories).
- **Primary File:** `data/raw/CICIDS2017/CICIDS2017.csv` (270,472,961 bytes)
- **SHA-256:** `0e1a2240c7ed8f41ee6afaafb5239031cc26db7c27f6c7412ece1e8b44312800`
- **Total Records:** 500,000 network flows (0 null labels, 0 missing values, 0 infinite values, 0 exact duplicates)
- **Total Features:** 78 bidirectional CICFlowMeter numerical features + 1 `Label` column (`79` columns total)
- **Classes:** 17 exact categories (`BENIGN` + 12 original CICIDS2017 attack categories + 4 extended 2026 threat categories)

## 2. Provenance & Class Distribution
### Original CICIDS2017 Categories (13 classes)
| Category | Samples |
| :--- | ---: |
| `BENIGN` | 261,278 |
| `DoS Hulk` | 35,417 |
| `PortScan` | 25,296 |
| `DDoS` | 20,961 |
| `DoS GoldenEye` | 4,443 |
| `DoS slowloris` | 3,813 |
| `DoS Slowhttptest` | 3,771 |
| `Bot` | 3,275 |
| `Web Attack  Brute Force` | 3,211 |
| `Web Attack  XSS` | 3,091 |
| `Infiltration` | 3,005 |
| `Web Attack  Sql Injection` | 3,002 |
| `Heartbleed` | 3,001 |

### Additional / Extended 2026 Threat Categories (4 classes — distinct from original UNB CICIDS2017)
| Category | Samples |
| :--- | ---: |
| `DDoS-HTTP3-RapidReset-2026` | 41,145 |
| `DDoS-Adaptive-AI-2026` | 33,516 |
| `Infiltration-AI-StealthC2-2026` | 33,516 |
| `WebAttack-AI-PromptInjection-2026` | 18,259 |

## 3. Preprocessing & Splits (Zero Data Leakage)
- `data/train/train.csv`: 350,000 flows (70% stratified across all 17 classes)
- `data/validation/val.csv`: 75,000 flows (15% stratified)
- `data/test/test.csv`: 75,000 flows (15% stratified held-out evaluation split)
- `SimpleImputer`, `LabelEncoder`, `StandardScaler`, `PCA` (10 components), and `RFE` (top 15 features) are fitted strictly on `train.csv` only.
