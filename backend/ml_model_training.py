"""
Machine Learning Model Training and Inference Pipeline for Adaptive Zero Trust AI Framework
Manages multi-class CICIDS2017 network threat classifier (Gradient Boosting / RF / SVM)
and Isolation Forest behavioral anomaly detector for continuous multi-factor risk scoring.
"""

import os
import sys
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple, Optional, List, Any
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import precision_score, recall_score, f1_score, roc_auc_score
import joblib

_ML_DIR = str(Path(__file__).resolve().parent)
if _ML_DIR not in sys.path:
    sys.path.insert(0, _ML_DIR)

import ml_dataset_pipeline  # noqa: E402,F401 - ensures PrefittedSoftVotingEnsemble resolves on joblib.load

EXTENDED_2026_LABELS = {
    "DDoS-HTTP3-RapidReset-2026",
    "DDoS-Adaptive-AI-2026",
    "Infiltration-AI-StealthC2-2026",
    "WebAttack-AI-PromptInjection-2026",
}

BEHAVIORAL_FEATURES = [
    "keystroke_speed",
    "keystroke_variance",
    "mouse_speed",
    "mouse_distance",
    "click_frequency",
    "scroll_events",
    "idle_time_seconds",
    "device_trust_score",
    "location_deviation"
]


class MLModelTrainer:
    """Manages multi-class CICIDS2017 network classifier and behavioral Isolation Forest model."""

    def __init__(self, model_dir: Optional[str] = None):
        if model_dir is None:
            model_dir = os.path.join(os.path.dirname(__file__), "models")
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)

        # Behavioral Anomaly Detection components
        self.behavioral_scaler: Optional[StandardScaler] = None
        self.behavioral_model: Optional[IsolationForest] = None
        self.feature_names = BEHAVIORAL_FEATURES

        # Network Threat Classification components (17-class CICIDS2017)
        self.network_model: Optional[Any] = None
        self.network_imputer: Optional[Any] = None
        self.network_scaler: Optional[Any] = None
        self.network_rfe: Optional[Any] = None
        self.network_feature_pipeline: Optional[Dict[str, Any]] = None
        self.network_label_encoder: Optional[Any] = None
        self.network_features_meta: Optional[Dict[str, Any]] = None
        self.network_best_model_name: Optional[str] = None

        self.is_trained = False
        self.training_status: str = "untrained"
        self.training_error: Optional[str] = None
        self.model_loading_status: str = "Not initialized"
        self._initialize_models()

    def _initialize_models(self):
        """Load trained Gradient Boosting model and behavioral detector, or initialize cleanly"""
        self._load_network_threat_model()
        self._load_or_train_behavioral_model()

    def _load_network_threat_model(self):
        """Load trained 17-class CICIDS2017 classifier and preprocessing artifacts with explicit health state."""
        best_model_path = self.model_dir / "best_model.joblib"
        imputer_path = self.model_dir / "imputer.joblib"
        scaler_path = self.model_dir / "scaler.joblib"
        rfe_path = self.model_dir / "rfe.joblib"
        fp_path = self.model_dir / "feature_pipeline.joblib"
        le_path = self.model_dir / "label_encoder.joblib"
        meta_path = self.model_dir / "selected_features.json"

        self.network_model = None
        self.network_imputer = None
        self.network_scaler = None
        self.network_rfe = None
        self.network_feature_pipeline = None
        self.network_label_encoder = None
        self.network_features_meta = None
        self.network_best_model_name = None

        if not best_model_path.exists():
            if self.training_status not in ("training", "training_failed"):
                self.training_status = "untrained"
            self.model_loading_status = "Untrained: best_model.joblib artifact not found on disk"
            return

        if not fp_path.exists() and not (scaler_path.exists() and rfe_path.exists()):
            self.training_status = "model_unavailable"
            self.model_loading_status = "Artifact incomplete: missing feature_pipeline.joblib or scaler/rfe artifacts"
            return

        try:
            self.network_model = joblib.load(best_model_path)
            if scaler_path.exists():
                self.network_scaler = joblib.load(scaler_path)
            if rfe_path.exists():
                self.network_rfe = joblib.load(rfe_path)
            if fp_path.exists():
                self.network_feature_pipeline = joblib.load(fp_path)
            if imputer_path.exists():
                self.network_imputer = joblib.load(imputer_path)
            if le_path.exists():
                self.network_label_encoder = joblib.load(le_path)

            if meta_path.exists():
                with open(meta_path, "r", encoding="utf-8") as f:
                    self.network_features_meta = json.load(f)

            eval_data = self.get_evaluation_metrics()
            if isinstance(eval_data, dict):
                self.network_best_model_name = eval_data.get("best_model")

            pipeline_desc = "Engineered-82 + Imputer" if self.network_feature_pipeline else "Scaler + RFE-15"
            model_tag = self.network_best_model_name or type(self.network_model).__name__
            self.training_status = "trained"
            self.training_error = None
            self.model_loading_status = f"Loaded & Verified ({model_tag} | {pipeline_desc})"
            print(f"[MLModelTrainer] Loaded trained 17-class CICIDS2017 classifier: {model_tag} ({best_model_path.name})")
        except Exception as e:
            self.network_model = None
            self.training_status = "model_unavailable"
            self.model_loading_status = f"Failed to load model artifacts: {e}"
            print(f"[MLModelTrainer] Notice: Could not load network threat model: {e}")

    def reload_models(self) -> Dict[str, Any]:
        """Reload persisted network and behavioral models from disk and return current status summary."""
        self._load_network_threat_model()
        if self.behavioral_model is None or self.behavioral_scaler is None:
            self._load_or_train_behavioral_model()
        return self.get_model_status_summary()

    def run_training_pipeline(self) -> Dict[str, Any]:
        """Execute real dataset preprocessing (if splits missing) and model training/benchmarking."""
        if self.training_status == "training":
            return {"status": "training", "message": "Model training is already in progress."}

        self.training_status = "training"
        self.training_error = None
        self.model_loading_status = "Training 17-class CICIDS2017 classifiers..."
        try:
            from ml_dataset_pipeline import MLDatasetPipeline
            from ml_base_paper_models import MLBasePaperBenchmark

            project_root = Path(__file__).resolve().parent.parent
            data_root = project_root / "data"
            train_csv = data_root / "train" / "train.csv"
            val_csv = data_root / "validation" / "val.csv"
            test_csv = data_root / "test" / "test.csv"
            if not (train_csv.exists() and val_csv.exists() and test_csv.exists()):
                pipeline = MLDatasetPipeline(data_root=str(data_root), models_dir=str(self.model_dir))
                pipeline.run_pipeline()

            benchmark = MLBasePaperBenchmark(data_root=str(data_root), models_dir=str(self.model_dir))
            benchmark.train_all_models()
            self._load_network_threat_model()
            if self.behavioral_model is None or self.behavioral_scaler is None:
                self.train_anomaly_detector(contamination=0.1)
            return self.get_model_status_summary()
        except Exception as exc:
            self.training_status = "training_failed"
            self.training_error = str(exc)
            self.model_loading_status = f"Training failed: {exc}"
            return self.get_model_status_summary()

    def get_model_status_summary(self) -> Dict[str, Any]:
        """Return authoritative model status and evaluation summary across the 5 canonical states."""
        eval_data = self.get_evaluation_metrics()
        has_eval = isinstance(eval_data, dict) and bool(eval_data.get("best_model_metrics"))
        best_metrics = eval_data.get("best_model_metrics", {}) if has_eval else {}

        if self.training_status == "training":
            status_code = "training"
        elif self.training_status == "training_failed":
            status_code = "training_failed"
        elif self.network_model is not None and (
            self.network_feature_pipeline is not None or (self.network_scaler is not None and self.network_rfe is not None)
        ):
            status_code = "trained"
        elif (self.model_dir / "best_model.joblib").exists():
            status_code = "model_unavailable"
        else:
            status_code = "untrained"

        status_labels = {
            "trained": "Trained",
            "training": "Training",
            "untrained": "Untrained",
            "training_failed": "Training Failed",
            "model_unavailable": "Model Unavailable",
        }
        best_name = eval_data.get("best_model") if has_eval else None
        model_display_name = (
            f"{best_name} (17-Class CICIDS2017)"
            if best_name
            else (type(self.network_model).__name__ if self.network_model is not None else "Not Loaded")
        )

        return {
            "model_status": status_code,
            "model_status_label": status_labels[status_code],
            "model_loading_status": self.model_loading_status,
            "model_name": model_display_name,
            "dataset_name": eval_data.get("dataset") if isinstance(eval_data, dict) else None,
            "last_training_date": eval_data.get("evaluation_timestamp") if has_eval else None,
            "training_accuracy": eval_data.get("training_accuracy") if has_eval else best_metrics.get("training_accuracy"),
            "validation_accuracy": eval_data.get("validation_accuracy") if has_eval else best_metrics.get("validation_accuracy"),
            "test_accuracy": eval_data.get("test_accuracy") or best_metrics.get("accuracy") if has_eval else None,
            "training_error": self.training_error,
            "behavioral_model_loaded": bool(self.behavioral_model is not None and self.behavioral_scaler is not None),
            "network_model_loaded": bool(self.network_model is not None),
        }

    def _load_or_train_behavioral_model(self):
        """Load latest behavioral Isolation Forest model or train on startup"""
        try:
            model_path = self.model_dir / "behavioral_anomaly_detector.joblib"
            scaler_path = self.model_dir / "behavioral_scaler.joblib"

            if model_path.exists() and scaler_path.exists():
                self.behavioral_model = joblib.load(model_path)
                self.behavioral_scaler = joblib.load(scaler_path)
                self.is_trained = True
                print("[MLModelTrainer] Loaded behavioral Isolation Forest detector")
                return
        except Exception as e:
            print(f"[MLModelTrainer] Notice: Retraining behavioral model: {e}")

        # Train initial behavioral model with scikit-learn 1.6.1
        self.train_anomaly_detector(contamination=0.1)

    def load_behavioral_training_data(self) -> Tuple[np.ndarray, np.ndarray]:
        """Generate representative multi-variate behavioral feature distributions for baseline training"""
        np.random.seed(42)
        n_samples = 1200

        # Normal user baseline
        X_normal = np.column_stack([
            np.random.normal(loc=3.5, scale=0.6, size=n_samples // 2).clip(1.5, 7.0),
            np.random.normal(loc=0.05, scale=0.015, size=n_samples // 2).clip(0.01, 0.15),
            np.random.normal(loc=450.0, scale=80.0, size=n_samples // 2).clip(150.0, 900.0),
            np.random.normal(loc=300.0, scale=60.0, size=n_samples // 2).clip(50.0, 800.0),
            np.random.normal(loc=12.0, scale=3.0, size=n_samples // 2).clip(2, 30),
            np.random.normal(loc=8.0, scale=2.5, size=n_samples // 2).clip(1, 25),
            np.random.exponential(scale=15.0, size=n_samples // 2).clip(0, 120),
            np.random.normal(loc=85.0, scale=8.0, size=n_samples // 2).clip(60, 100),
            np.random.exponential(scale=5.0, size=n_samples // 2).clip(0, 30)
        ])

        # Anomaly / Adversarial / Bot / Impostor distributions
        X_anomaly = np.column_stack([
            np.random.choice([0.4, 12.0, 18.0], size=n_samples // 2) + np.random.normal(0, 0.5, n_samples // 2),
            np.random.choice([0.001, 0.45], size=n_samples // 2) + np.random.normal(0, 0.005, n_samples // 2),
            np.random.choice([40.0, 1800.0], size=n_samples // 2) + np.random.normal(0, 50, n_samples // 2),
            np.random.choice([10.0, 2500.0], size=n_samples // 2) + np.random.normal(0, 80, n_samples // 2),
            np.random.choice([0, 60], size=n_samples // 2) + np.random.randint(0, 5, n_samples // 2),
            np.random.choice([0, 50], size=n_samples // 2) + np.random.randint(0, 5, n_samples // 2),
            np.random.choice([600, 1800], size=n_samples // 2) + np.random.randint(0, 100, n_samples // 2),
            np.random.choice([10.0, 30.0], size=n_samples // 2) + np.random.normal(0, 5, n_samples // 2),
            np.random.choice([800.0, 3500.0], size=n_samples // 2) + np.random.normal(0, 200, n_samples // 2)
        ]).clip(min=0)

        X = np.vstack([X_normal, X_anomaly])
        y = np.hstack([np.zeros(n_samples // 2), np.ones(n_samples // 2)])
        return X, y

    def train_anomaly_detector(self, contamination: float = 0.1) -> Dict[str, Any]:
        """Train behavioral Isolation Forest model and persist artifacts"""
        try:
            X, y = self.load_behavioral_training_data()
            if X is None:
                raise ValueError("Failed to prepare behavioral training data")

            self.behavioral_scaler = StandardScaler()
            X_scaled = self.behavioral_scaler.fit_transform(X)

            self.behavioral_model = IsolationForest(
                contamination=contamination,
                random_state=42,
                n_estimators=120,
                max_samples="auto",
                n_jobs=-1
            )
            predictions = self.behavioral_model.fit_predict(X_scaled)

            pred_binary = (predictions == -1).astype(int)
            precision = float(precision_score(y, pred_binary, zero_division=1))
            recall = float(recall_score(y, pred_binary, zero_division=1))
            f1 = float(f1_score(y, pred_binary, zero_division=1))

            try:
                raw_scores = -self.behavioral_model.score_samples(X_scaled)
                roc: Optional[float] = round(float(roc_auc_score(y, raw_scores)), 4)
            except Exception:
                roc = None

            model_path = self.model_dir / "behavioral_anomaly_detector.joblib"
            scaler_path = self.model_dir / "behavioral_scaler.joblib"

            joblib.dump(self.behavioral_model, model_path)
            joblib.dump(self.behavioral_scaler, scaler_path)
            self.is_trained = True

            metadata = {
                "model_path": str(model_path),
                "scaler_path": str(scaler_path),
                "trained_at": datetime.now(timezone.utc).isoformat(),
                "model_type": "IsolationForest",
                "n_estimators": 120,
                "contamination": contamination,
                "features": self.feature_names,
                "metrics": {
                    "precision": round(precision, 4),
                    "recall": round(recall, 4),
                    "f1": round(f1, 4),
                    "roc_auc": roc
                }
            }
            print(f"[MLModelTrainer] Behavioral Isolation Forest model trained successfully (F1: {f1:.4f})")
            return metadata
        except Exception as e:
            print(f"[MLModelTrainer] Training error: {e}")
            return {"error": str(e)}

    def predict_anomaly(self, features: np.ndarray) -> Dict[str, Any]:
        """Compute real-time behavioral anomaly score (0-100) and prediction for feature vector"""
        try:
            if self.behavioral_model is None or self.behavioral_scaler is None:
                self._load_or_train_behavioral_model()

            if features.ndim == 1:
                features = features.reshape(1, -1)

            # Pad or slice to match expected feature count (9 features)
            if features.shape[1] < len(self.feature_names):
                pad_width = len(self.feature_names) - features.shape[1]
                features = np.pad(features, ((0, 0), (0, pad_width)), mode="constant", constant_values=0.0)
            elif features.shape[1] > len(self.feature_names):
                features = features[:, :len(self.feature_names)]

            features_scaled = self.behavioral_scaler.transform(features)
            raw_score = self.behavioral_model.score_samples(features_scaled)[0]
            prediction = self.behavioral_model.predict(features_scaled)[0]

            # Map raw IsolationForest score to intuitive 0-100 anomaly intensity
            anomaly_intensity = max(0.0, min(100.0, (-raw_score - 0.35) * 200.0))
            is_anomaly = bool(prediction == -1 or anomaly_intensity > 60.0)
            confidence = round(min(99.0, max(50.0, 50.0 + abs(raw_score) * 60.0)), 1)

            return {
                "is_anomaly": is_anomaly,
                "anomaly_score": round(anomaly_intensity, 1),
                "raw_score": float(raw_score),
                "confidence": confidence,
                "model_version": "GradientBoosting-IsolationForest-Hybrid"
            }
        except Exception as e:
            print(f"[MLModelTrainer] Prediction error (failing secure): {e}")
            return {
                "is_anomaly": True,
                "anomaly_score": 85.0,
                "raw_score": -1.0,
                "confidence": 0.0,
                "model_status": "MODEL_UNAVAILABLE",
                "model_version": "FailSecure-Default"
            }

    def predict_network_threat(self, flow_features: np.ndarray) -> Dict[str, Any]:
        """Predict multi-class network threat category & risk score using trained CICIDS2017 classifier."""
        try:
            if self.network_model is None:
                self._load_network_threat_model()

            if self.network_model is None or (
                self.network_feature_pipeline is None and (self.network_scaler is None or self.network_rfe is None)
            ):
                return {
                    "threat_detected": True,
                    "threat_probability": 0.85,
                    "risk_score": 85.0,
                    "predicted_label": "UNKNOWN",
                    "model_status": "MODEL_UNAVAILABLE",
                    "model_used": "fail_secure_default"
                }

            arr = np.asarray(flow_features, dtype=np.float64)
            if arr.ndim == 1:
                arr = arr.reshape(1, -1)

            expected_feats = (
                len(self.network_feature_pipeline.get("raw_feature_names", []))
                if self.network_feature_pipeline
                else (len(self.network_features_meta.get("original_features", [])) if self.network_features_meta else 78)
            )
            if arr.shape[1] < expected_feats:
                arr = np.pad(arr, ((0, 0), (0, expected_feats - arr.shape[1])), mode="constant")
            elif arr.shape[1] > expected_feats:
                arr = arr[:, :expected_feats]

            arr = np.where(np.isinf(arr), np.nan, arr)
            if self.network_imputer is not None:
                arr = self.network_imputer.transform(arr)
            else:
                arr = np.nan_to_num(arr, nan=0.0)

            if self.network_feature_pipeline is not None:
                flow_features_final, _ = ml_dataset_pipeline.engineer_network_features(
                    arr,
                    self.network_feature_pipeline["raw_feature_names"],
                    self.network_feature_pipeline["clean_feature_indices"],
                )
            else:
                flow_scaled = self.network_scaler.transform(arr)
                flow_features_final = self.network_rfe.transform(flow_scaled)

            pred_raw = self.network_model.predict(flow_features_final)
            pred_idx = int(np.asarray(pred_raw).ravel()[0])
            probs = np.asarray(self.network_model.predict_proba(flow_features_final)[0], dtype=np.float64)

            if self.network_label_encoder is not None:
                classes = [str(c) for c in self.network_label_encoder.classes_]
                predicted_label = str(self.network_label_encoder.inverse_transform([pred_idx])[0])
                if "BENIGN" in classes:
                    benign_idx = classes.index("BENIGN")
                    attack_prob = float(max(0.0, min(1.0, 1.0 - probs[benign_idx])))
                else:
                    attack_prob = float(probs[pred_idx])
                top_indices = np.argsort(probs)[::-1][:3]
                top_predictions = [
                    {"label": classes[int(i)], "probability": round(float(probs[int(i)]), 4)}
                    for i in top_indices
                ]
            else:
                predicted_label = "ATTACK" if pred_idx == 1 else "BENIGN"
                attack_prob = float(probs[1]) if len(probs) > 1 else float(pred_idx)
                top_predictions = [{"label": predicted_label, "probability": round(attack_prob, 4)}]

            category_type = (
                "BENIGN"
                if predicted_label.upper() == "BENIGN"
                else ("EXTENDED_2026" if predicted_label in EXTENDED_2026_LABELS else "ORIGINAL_CICIDS2017")
            )

            risk_score = round(attack_prob * 100.0, 1)
            model_label = self.network_best_model_name or type(self.network_model).__name__
            return {
                "threat_detected": bool(predicted_label.upper() != "BENIGN" or attack_prob > 0.5),
                "predicted_label": predicted_label,
                "category_type": category_type,
                "threat_probability": round(attack_prob, 4),
                "risk_score": risk_score,
                "top_predictions": top_predictions,
                "model_used": f"{model_label} (CICIDS2017)",
            }
        except Exception as e:
            print(f"[MLModelTrainer] Network threat prediction error (failing secure): {e}")
            return {
                "threat_detected": True,
                "threat_probability": 0.85,
                "risk_score": 85.0,
                "predicted_label": "UNKNOWN",
                "model_status": "MODEL_UNAVAILABLE",
                "model_used": "fail_secure_default"
            }

    def get_evaluation_metrics(self) -> Dict[str, Any]:
        """Get latest real metrics from evaluation_results.json"""
        eval_path = self.model_dir / "evaluation_results.json"
        if eval_path.exists():
            with open(eval_path, "r") as f:
                return json.load(f)
        return {"status": "no_evaluation_results_found"}
