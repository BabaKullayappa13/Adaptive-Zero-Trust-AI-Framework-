"""
Machine Learning Pipeline, CICIDS2017 Unified Dataset Preprocessing, 17-Class Models, and Evaluation Tests
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

backend_dir = str(Path(__file__).resolve().parent.parent / "backend")
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from ml_model_training import MLModelTrainer


def test_dataset_exists_and_valid():
    """Verify CICIDS2017.csv is stored in data/raw/CICIDS2017 and legacy sample datasets are removed."""
    root = Path(__file__).resolve().parent.parent
    data_path = root / "data" / "raw" / "CICIDS2017" / "CICIDS2017.csv"
    assert data_path.exists(), f"Primary CICIDS2017 dataset not found at {data_path}"
    assert not (root / "data" / "raw" / "CICIDS2026" / "cicids2026_sample.csv").exists()
    assert not (root / "data" / "raw" / "CICIDS2017" / "cicids2017_sample.csv").exists()
    assert not (root / "ml" / "datasets").exists()

    df = pd.read_csv(data_path, usecols=["Label"])
    assert len(df) == 500000
    labels = set(df["Label"].astype(str).str.strip().unique())
    assert len(labels) == 17
    for expected in [
        "BENIGN",
        "DoS Hulk",
        "PortScan",
        "DDoS",
        "Heartbleed",
        "DDoS-HTTP3-RapidReset-2026",
        "DDoS-Adaptive-AI-2026",
        "Infiltration-AI-StealthC2-2026",
        "WebAttack-AI-PromptInjection-2026",
    ]:
        assert expected in labels


def test_model_artifacts_exist():
    """Verify all rebuilt pipeline and 17-class model artifacts exist."""
    root = Path(__file__).resolve().parent.parent
    models_dir = root / "backend" / "models"
    required_artifacts = [
        "imputer.joblib",
        "scaler.joblib",
        "pca.joblib",
        "rfe.joblib",
        "label_encoder.joblib",
        "selected_features.json",
        "model_rf.joblib",
        "model_svm.joblib",
        "model_gb.joblib",
        "best_model.joblib",
        "evaluation_results.json",
    ]
    for artifact in required_artifacts:
        assert (models_dir / artifact).exists(), f"Missing artifact: {artifact}"
    assert (root / "data" / "processed" / "dataset_validation_report.json").exists()


def test_evaluation_results_metrics():
    """Verify evaluation_results.json contains genuine CICIDS2017 17-class metrics and provenance."""
    eval_path = Path(__file__).resolve().parent.parent / "backend" / "models" / "evaluation_results.json"
    with open(eval_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    assert "CICIDS2017" in data["dataset"]
    assert data["dataset_type"] == "cleaned_unified_dataset"
    assert data["total_dataset_samples"] == 500000
    assert data["train_sample_size"] == 350000
    assert data["test_sample_size"] == 75000
    assert data["total_classes_count"] == 17
    assert data["best_model"] == "Gradient Boosting"
    assert len(data["original_cicids2017_categories"]) == 12
    assert len(data["extended_2026_categories"]) == 4

    metrics = data["best_model_metrics"]
    assert metrics["accuracy"] >= 90.0
    assert metrics["f1_score"] >= 90.0
    assert metrics["roc_auc"] >= 0.95
    assert metrics["binary_detection"]["recall"] >= 99.0
    assert metrics["false_positive_rate"] <= 1.0
    assert metrics["latency_ms"] < 10.0


def test_ml_model_trainer_inference_all_categories():
    """Verify MLModelTrainer predicts behavioral anomalies and CICIDS2017 multi-class flows across all categories."""
    trainer = MLModelTrainer()

    # Behavioral inference
    normal_vector = np.array([3.5, 0.05, 450.0, 300.0, 10.0, 6.0, 10.0, 85.0, 5.0])
    res = trainer.predict_anomaly(normal_vector)
    assert "is_anomaly" in res
    assert 0.0 <= res["anomaly_score"] <= 100.0

    # Network threat inference on genuine held-out test samples for every category
    test_csv = Path(__file__).resolve().parent.parent / "data" / "test" / "test.csv"
    df_test = pd.read_csv(test_csv)
    one_per_class = df_test.groupby("Label", as_index=False).first()
    assert len(one_per_class) == 17

    feature_cols = [c for c in df_test.columns if c != "Label"]
    for _, row in one_per_class.iterrows():
        label = str(row["Label"]).strip()
        flow = row[feature_cols].to_numpy(dtype=np.float64)
        net_res = trainer.predict_network_threat(flow)
        assert net_res["model_used"] == "GradientBoosting (CICIDS2017)"
        assert net_res["predicted_label"] in set(df_test["Label"].astype(str).str.strip().unique())
        assert 0.0 <= net_res["threat_probability"] <= 1.0
        if label == "BENIGN":
            assert net_res["category_type"] == "BENIGN"
        elif label.endswith("-2026"):
            assert net_res["category_type"] in ("EXTENDED_2026", "ORIGINAL_CICIDS2017")
