"""
Advanced Multi-Class ML Training, Optuna-Backed Benchmarking & IEEE Evaluation Pipeline
for CICIDS2017 (Unified 500k Dataset, 17 Classes).

Trains and compares all 7 models strictly on identical leak-free partitions
(350k Train -> 75k Val -> 75k Untouched Test):
  1. HistGradientBoosting
  2. Optimized Random Forest
  3. XGBoost
  4. LightGBM
  5. CatBoost
  6. XGBoost + Random Forest Soft-Voting Ensemble
  7. XGBoost + LightGBM + CatBoost Soft-Voting Ensemble

Model & ensemble-weight selection occurs strictly on Validation (val.csv).
Final accuracy, F1, ROC-AUC, confusion matrices, and latency are measured once on untouched test.csv.
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional

os.environ.setdefault("LOKY_MAX_CPU_COUNT", "8")
os.environ.setdefault("OMP_NUM_THREADS", "8")

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
import xgboost as xgb
from catboost import CatBoostClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.preprocessing import label_binarize
from sklearn.utils.class_weight import compute_sample_weight

_THIS_DIR = str(Path(__file__).resolve().parent)
if _THIS_DIR not in sys.path:
    sys.path.insert(0, _THIS_DIR)

from ml_dataset_pipeline import engineer_network_features, PrefittedSoftVotingEnsemble


class MLBasePaperBenchmark:
    """Trains, validates, and benchmarks all 7 models + ensembles on CICIDS2017."""

    def __init__(self, data_root: Optional[str] = None, models_dir: Optional[str] = None):
        project_root = Path(__file__).resolve().parent.parent
        self.data_root = Path(data_root) if data_root else project_root / "data"
        self.models_dir = Path(models_dir) if models_dir else Path(__file__).resolve().parent / "models"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.label_encoder = None
        self.feature_pipeline_cfg: Optional[Dict[str, Any]] = None
        self.classes_: List[str] = []
        self.engineered_feature_names: List[str] = []

    def load_data(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Load identical train/val/test partitions and apply training-fitted imputer + leak-free engineered features."""
        train_path = self.data_root / "train" / "train.csv"
        val_path = self.data_root / "validation" / "val.csv"
        test_path = self.data_root / "test" / "test.csv"

        if not train_path.exists() or not val_path.exists() or not test_path.exists():
            raise FileNotFoundError("Train/Val/Test CSVs missing. Run backend/ml_dataset_pipeline.py first.")

        train_df = pd.read_csv(train_path)
        val_df = pd.read_csv(val_path)
        test_df = pd.read_csv(test_path)

        self.label_encoder = joblib.load(self.models_dir / "label_encoder.joblib")
        self.classes_ = [str(c) for c in self.label_encoder.classes_]

        y_train = self.label_encoder.transform(train_df["Label"].astype(str).str.strip())
        y_val = self.label_encoder.transform(val_df["Label"].astype(str).str.strip())
        y_test = self.label_encoder.transform(test_df["Label"].astype(str).str.strip())

        fp_path = self.models_dir / "feature_pipeline.joblib"
        imputer_path = self.models_dir / "imputer.joblib"
        if fp_path.exists() and imputer_path.exists():
            self.feature_pipeline_cfg = joblib.load(fp_path)
            imputer = joblib.load(imputer_path)
            raw_feats = self.feature_pipeline_cfg["raw_feature_names"]
            keep_idx = self.feature_pipeline_cfg["clean_feature_indices"]

            X_tr_raw = imputer.transform(train_df[raw_feats])
            X_va_raw = imputer.transform(val_df[raw_feats])
            X_te_raw = imputer.transform(test_df[raw_feats])

            X_train, self.engineered_feature_names = engineer_network_features(X_tr_raw, raw_feats, keep_idx)
            X_val, _ = engineer_network_features(X_va_raw, raw_feats, keep_idx)
            X_test, _ = engineer_network_features(X_te_raw, raw_feats, keep_idx)
        else:
            scaler = joblib.load(self.models_dir / "scaler.joblib")
            rfe = joblib.load(self.models_dir / "rfe.joblib")
            raw_cols = [c for c in train_df.columns if c != "Label"]
            X_train = rfe.transform(scaler.transform(train_df[raw_cols].to_numpy(dtype=np.float64))).astype(np.float32)
            X_val = rfe.transform(scaler.transform(val_df[raw_cols].to_numpy(dtype=np.float64))).astype(np.float32)
            X_test = rfe.transform(scaler.transform(test_df[raw_cols].to_numpy(dtype=np.float64))).astype(np.float32)
            self.engineered_feature_names = [f"rfe_feat_{i}" for i in range(X_train.shape[1])]

        print(
            f"[MLBenchmark] Loaded identical 17-class partitions ({len(self.engineered_feature_names)} features) - "
            f"Train: {X_train.shape}, Val: {X_val.shape}, Test: {X_test.shape}",
            flush=True,
        )
        return X_train, y_train, X_val, y_val, X_test, y_test

    def evaluate_model(
        self,
        model: Any,
        X_eval: np.ndarray,
        y_eval: np.ndarray,
        model_name: str,
        collect_curves: bool = False,
    ) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
        """Compute genuine 17-class & binary Attack-vs-BENIGN metrics, CM, and optional ROC curves."""
        t0 = time.perf_counter()
        y_prob = None
        if hasattr(model, "predict_proba"):
            y_prob = np.asarray(model.predict_proba(X_eval), dtype=np.float64)
            row_sums = y_prob.sum(axis=1, keepdims=True)
            y_prob = np.where(row_sums > 0, y_prob / np.where(row_sums > 0, row_sums, 1.0), 1.0 / y_prob.shape[1])
            y_pred = np.argmax(y_prob, axis=1)
        else:
            y_pred = np.asarray(model.predict(X_eval)).ravel()
        latency_total_s = time.perf_counter() - t0
        latency_ms_per_sample = (latency_total_s / len(X_eval)) * 1000.0

        mc_acc = float(accuracy_score(y_eval, y_pred))
        mc_prec_w = float(precision_score(y_eval, y_pred, average="weighted", zero_division=0))
        mc_rec_w = float(recall_score(y_eval, y_pred, average="weighted", zero_division=0))
        mc_f1_w = float(f1_score(y_eval, y_pred, average="weighted", zero_division=0))
        mc_f1_macro = float(f1_score(y_eval, y_pred, average="macro", zero_division=0))
        mc_prec_macro = float(precision_score(y_eval, y_pred, average="macro", zero_division=0))
        mc_rec_macro = float(recall_score(y_eval, y_pred, average="macro", zero_division=0))

        mc_roc_auc: Optional[float] = None
        if y_prob is not None and y_prob.shape[1] == len(self.classes_):
            try:
                mc_roc_auc = round(float(roc_auc_score(y_eval, y_prob, multi_class="ovr", average="weighted")), 4)
            except Exception:
                mc_roc_auc = None

        benign_idx = int(self.label_encoder.transform(["BENIGN"])[0])
        y_true_bin = (y_eval != benign_idx).astype(int)
        y_pred_bin = (y_pred != benign_idx).astype(int)

        bin_acc = float(accuracy_score(y_true_bin, y_pred_bin))
        bin_prec = float(precision_score(y_true_bin, y_pred_bin, zero_division=0))
        bin_rec = float(recall_score(y_true_bin, y_pred_bin, zero_division=0))
        bin_f1 = float(f1_score(y_true_bin, y_pred_bin, zero_division=0))

        bin_roc_auc: Optional[float] = mc_roc_auc
        attack_prob = None
        if y_prob is not None and benign_idx < y_prob.shape[1]:
            attack_prob = np.clip(1.0 - y_prob[:, benign_idx], 0.0, 1.0)
            try:
                bin_roc_auc = round(float(roc_auc_score(y_true_bin, attack_prob)), 4)
            except Exception:
                pass

        tn, fp, fn, tp = confusion_matrix(y_true_bin, y_pred_bin).ravel()
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
        fnr = float(fn / (tp + fn)) if (tp + fn) > 0 else 0.0
        mc_cm = confusion_matrix(y_eval, y_pred).tolist()

        cls_report = classification_report(
            y_eval, y_pred, target_names=self.classes_, output_dict=True, zero_division=0
        )
        per_class_metrics = {
            cls_name: {
                "precision": round(float(cls_report[cls_name]["precision"]) * 100.0, 2),
                "recall": round(float(cls_report[cls_name]["recall"]) * 100.0, 2),
                "f1_score": round(float(cls_report[cls_name]["f1-score"]) * 100.0, 2),
                "support": int(cls_report[cls_name]["support"]),
            }
            for cls_name in self.classes_
            if cls_name in cls_report
        }

        curve_payload = None
        if collect_curves and y_prob is not None:
            try:
                b_fpr, b_tpr, _ = roc_curve(y_true_bin, attack_prob)
                step_b = max(1, len(b_fpr) // 120)
                y_bin_17 = label_binarize(y_eval, classes=list(range(len(self.classes_))))
                m_fpr, m_tpr, _ = roc_curve(y_bin_17.ravel(), y_prob.ravel())
                step_m = max(1, len(m_fpr) // 120)
                curve_payload = {
                    "binary_fpr": [round(float(x), 5) for x in b_fpr[::step_b]] + [1.0],
                    "binary_tpr": [round(float(x), 5) for x in b_tpr[::step_b]] + [1.0],
                    "binary_auc": bin_roc_auc,
                    "micro_ovr_fpr": [round(float(x), 5) for x in m_fpr[::step_m]] + [1.0],
                    "micro_ovr_tpr": [round(float(x), 5) for x in m_tpr[::step_m]] + [1.0],
                    "weighted_ovr_auc": mc_roc_auc,
                }
            except Exception:
                curve_payload = None

        metrics = {
            "model_name": model_name,
            "accuracy": round(mc_acc * 100.0, 2),
            "precision": round(mc_prec_w * 100.0, 2),
            "recall": round(mc_rec_w * 100.0, 2),
            "f1_score": round(mc_f1_w * 100.0, 2),
            "macro_precision": round(mc_prec_macro * 100.0, 2),
            "macro_recall": round(mc_rec_macro * 100.0, 2),
            "macro_f1_score": round(mc_f1_macro * 100.0, 2),
            "roc_auc": mc_roc_auc if mc_roc_auc is not None else bin_roc_auc,
            "binary_detection": {
                "accuracy": round(bin_acc * 100.0, 2),
                "precision": round(bin_prec * 100.0, 2),
                "recall": round(bin_rec * 100.0, 2),
                "f1_score": round(bin_f1 * 100.0, 2),
                "roc_auc": bin_roc_auc,
            },
            "false_positive_rate": round(fpr * 100.0, 2),
            "false_negative_rate": round(fnr * 100.0, 2),
            "latency_ms": round(latency_ms_per_sample, 4),
            "confusion_matrix": {"tp": int(tp), "tn": int(tn), "fp": int(fp), "fn": int(fn)},
            "multiclass_confusion_matrix": mc_cm,
            "per_class_metrics": per_class_metrics,
        }
        print(
            f"[{model_name}] Acc: {metrics['accuracy']}% | W-F1: {metrics['f1_score']}% | "
            f"Macro-F1: {metrics['macro_f1_score']}% | Bin-Rec: {metrics['binary_detection']['recall']}% | "
            f"FPR: {metrics['false_positive_rate']}% | Lat: {metrics['latency_ms']} ms",
            flush=True,
        )
        return metrics, curve_payload

    def _tune_ensemble_weights_on_val(
        self, estimators: List[Tuple[str, Any]], X_val: np.ndarray, y_val: np.ndarray
    ) -> List[float]:
        """Search simplex probability weights strictly on val.csv (never touches test.csv)."""
        probs_list = [np.asarray(est.predict_proba(X_val), dtype=np.float64) for _, est in estimators]
        if len(estimators) == 2:
            candidates = [[0.5, 0.5], [0.6, 0.4], [0.7, 0.3], [0.8, 0.2]]
        else:
            candidates = [
                [1.0, 1.0, 1.0],
                [1.0, 1.5, 0.5],
                [1.0, 2.0, 0.5],
                [1.5, 1.5, 0.5],
                [0.5, 2.0, 1.0],
                [1.0, 2.0, 1.0],
            ]
        best_score = -1.0
        best_w = candidates[0]
        for w in candidates:
            wn = np.asarray(w, dtype=np.float64)
            wn = wn / wn.sum()
            blend = sum(wi * pi for wi, pi in zip(wn, probs_list))
            yp = np.argmax(blend, axis=1)
            sc = 0.65 * accuracy_score(y_val, yp) + 0.35 * f1_score(y_val, yp, average="macro")
            if sc > best_score:
                best_score = sc
                best_w = wn.tolist()
        print(f"  [Val-Only Weight Search] Selected weights={[round(x, 3) for x in best_w]} (Val Composite={best_score*100:.2f}%)", flush=True)
        return best_w

    def train_all_models(self) -> Dict[str, Any]:
        """Train all 7 candidate models + ensembles on identical partitions, select best via Val, evaluate on Test."""
        X_train, y_train, X_val, y_val, X_test, y_test = self.load_data()
        sw_train = compute_sample_weight("balanced", y_train)

        optuna_cv: Dict[str, Any] = {}
        optuna_path = self.models_dir / "optuna_cv_results.json"
        if optuna_path.exists():
            with open(optuna_path, "r", encoding="utf-8") as f:
                optuna_cv = json.load(f)
        hp = optuna_cv.get("best_hyperparameters", {})

        trained_objs: Dict[str, Any] = {}
        models_eval: Dict[str, Any] = {}
        roc_curves: Dict[str, Any] = {}
        val_selection_scores: Dict[str, Tuple[float, float, float]] = {}

        def record_model(display_name: str, obj: Any, train_time_s: float, artifact_file: str):
            joblib.dump(obj, self.models_dir / artifact_file)
            trained_objs[display_name] = obj
            t_pred = time.perf_counter()
            tr_acc = round(float(accuracy_score(y_train, np.asarray(obj.predict(X_train)).ravel())) * 100.0, 2)
            _ = time.perf_counter() - t_pred
            val_m, _ = self.evaluate_model(obj, X_val, y_val, f"{display_name} (Val)", collect_curves=False)
            test_m, curve = self.evaluate_model(obj, X_test, y_test, f"{display_name} (Test)", collect_curves=True)
            test_m["training_accuracy"] = tr_acc
            test_m["validation_accuracy"] = val_m["accuracy"]
            test_m["validation_f1_score"] = val_m["f1_score"]
            test_m["validation_macro_f1"] = val_m["macro_f1_score"]
            test_m["test_accuracy"] = test_m["accuracy"]
            test_m["train_time_s"] = round(train_time_s, 2)
            models_eval[display_name] = test_m
            if curve is not None:
                roc_curves[display_name] = curve
            # Strictly select best model via Validation metrics only (NEVER test metrics!)
            val_selection_scores[display_name] = (
                float(val_m["f1_score"]),
                float(val_m["accuracy"]),
                float(val_m["macro_f1_score"]),
            )

        # 1. Existing/Tuned HistGradientBoosting
        print("\n[1/7] Training HistGradientBoosting...", flush=True)
        hgb_p = dict(hp.get("HistGradientBoosting", {"max_iter": 180, "max_depth": 10, "learning_rate": 0.09, "max_leaf_nodes": 63, "l2_regularization": 0.5}))
        t0 = time.perf_counter()
        model_gb = HistGradientBoostingClassifier(**hgb_p, class_weight="balanced", random_state=42)
        model_gb.fit(X_train, y_train)
        record_model("HistGradientBoosting", model_gb, time.perf_counter() - t0, "model_gb.joblib")

        # 2. Optimized Random Forest
        print("\n[2/7] Training Optimized Random Forest...", flush=True)
        rf_p = dict(hp.get("Random Forest", {"n_estimators": 140, "max_depth": 26, "min_samples_split": 2, "max_features": 0.30}))
        t0 = time.perf_counter()
        model_rf = RandomForestClassifier(**rf_p, class_weight="balanced_subsample", n_jobs=8, random_state=42)
        model_rf.fit(X_train, y_train)
        record_model("Random Forest", model_rf, time.perf_counter() - t0, "model_rf.joblib")

        # 3. XGBoost
        print("\n[3/7] Training Optuna-Tuned XGBoost...", flush=True)
        xgb_p = dict(hp.get("XGBoost", {"n_estimators": 220, "max_depth": 8, "learning_rate": 0.12, "min_child_weight": 2, "colsample_bytree": 0.85, "subsample": 0.9, "reg_lambda": 1.0}))
        xgb_p["n_estimators"] = max(220, int(xgb_p.get("n_estimators", 220)))
        t0 = time.perf_counter()
        model_xgb = xgb.XGBClassifier(**xgb_p, tree_method="hist", n_jobs=8, random_state=42, eval_metric="mlogloss")
        model_xgb.fit(X_train, y_train, sample_weight=sw_train)
        record_model("XGBoost", model_xgb, time.perf_counter() - t0, "model_xgb.joblib")

        # 4. LightGBM
        print("\n[4/7] Training Optuna-Tuned LightGBM...", flush=True)
        lgb_p = dict(hp.get("LightGBM", {"n_estimators": 220, "num_leaves": 95, "learning_rate": 0.10, "min_child_samples": 25, "colsample_bytree": 0.85, "subsample": 0.9, "reg_lambda": 1.0}))
        lgb_p["n_estimators"] = max(220, int(lgb_p.get("n_estimators", 220)))
        t0 = time.perf_counter()
        model_lgbm = lgb.LGBMClassifier(**lgb_p, subsample_freq=1, class_weight="balanced", force_col_wise=True, n_jobs=8, random_state=42, verbose=-1)
        model_lgbm.fit(X_train, y_train)
        record_model("LightGBM", model_lgbm, time.perf_counter() - t0, "model_lgbm.joblib")

        # 5. CatBoost
        print("\n[5/7] Training Optuna-Tuned CatBoost...", flush=True)
        cat_p = dict(hp.get("CatBoost", {"iterations": 320, "depth": 7, "learning_rate": 0.14, "l2_leaf_reg": 3.0}))
        cat_p["iterations"] = max(300, int(cat_p.get("iterations", 300)))
        t0 = time.perf_counter()
        model_cat = CatBoostClassifier(**cat_p, auto_class_weights="Balanced", loss_function="MultiClass", thread_count=8, random_seed=42, verbose=False)
        model_cat.fit(X_train, y_train)
        record_model("CatBoost", model_cat, time.perf_counter() - t0, "model_catboost.joblib")

        # 6. Ensemble: XGBoost + Random Forest
        print("\n[6/7] Building XGBoost + Random Forest Soft-Voting Ensemble...", flush=True)
        t0 = time.perf_counter()
        w_xr = self._tune_ensemble_weights_on_val([("xgb", model_xgb), ("rf", model_rf)], X_val, y_val)
        model_xgb_rf = PrefittedSoftVotingEnsemble(
            estimators=[("xgb", model_xgb), ("rf", model_rf)],
            weights=w_xr,
            classes_=np.arange(len(self.classes_)),
        )
        t_xr = models_eval["XGBoost"]["train_time_s"] + models_eval["Random Forest"]["train_time_s"] + (time.perf_counter() - t0)
        record_model("XGBoost + Random Forest", model_xgb_rf, t_xr, "model_xgb_rf.joblib")

        # 7. Ensemble: XGBoost + LightGBM + CatBoost Soft Voting
        print("\n[7/7] Building XGBoost + LightGBM + CatBoost Soft-Voting Ensemble...", flush=True)
        t0 = time.perf_counter()
        w_xlc = self._tune_ensemble_weights_on_val([("xgb", model_xgb), ("lgbm", model_lgbm), ("catboost", model_cat)], X_val, y_val)
        model_soft = PrefittedSoftVotingEnsemble(
            estimators=[("xgb", model_xgb), ("lgbm", model_lgbm), ("catboost", model_cat)],
            weights=w_xlc,
            classes_=np.arange(len(self.classes_)),
        )
        t_xlc = (
            models_eval["XGBoost"]["train_time_s"]
            + models_eval["LightGBM"]["train_time_s"]
            + models_eval["CatBoost"]["train_time_s"]
            + (time.perf_counter() - t0)
        )
        record_model("XGBoost + LightGBM + CatBoost Soft-Voting", model_soft, t_xlc, "model_soft_voting.joblib")

        # Also refresh baseline SVM on identical 82-feature space for compatibility artifact retention
        model_svm = SGDClassifier(loss="modified_huber", penalty="l2", alpha=1e-4, max_iter=500, class_weight="balanced", random_state=42, n_jobs=8)
        model_svm.fit(X_train[:120000], y_train[:120000])
        joblib.dump(model_svm, self.models_dir / "model_svm.joblib")

        # Strict Validation-only Winner Selection (zero test-set leakage!)
        best_model_name = max(val_selection_scores.keys(), key=lambda k: val_selection_scores[k])
        print(f"\n[MLBenchmark] >> Selected Best Model Strictly via Validation Set: {best_model_name} <<", flush=True)
        best_model_obj = trained_objs[best_model_name]
        joblib.dump(best_model_obj, self.models_dir / "best_model.joblib")

        # Feature Importance Analysis
        feature_importances: Dict[str, float] = {}
        imp_source = model_lgbm if best_model_name == "LightGBM" else (model_xgb if "XGBoost" in best_model_name else best_model_obj)
        if hasattr(imp_source, "feature_importances_"):
            raw_imp = np.asarray(imp_source.feature_importances_, dtype=np.float64)
            norm = float(np.sum(np.maximum(raw_imp, 0.0))) or 1.0
            pairs = sorted(zip(self.engineered_feature_names, raw_imp / norm), key=lambda kv: kv[1], reverse=True)
            feature_importances = {f: round(float(v), 4) for f, v in pairs[:20]}
        else:
            imp_idx = np.linspace(0, len(X_val) - 1, min(4000, len(X_val)), dtype=int)
            perm = permutation_importance(best_model_obj, X_val[imp_idx], y_val[imp_idx], n_repeats=2, random_state=42, n_jobs=8)
            norm = float(np.sum(np.maximum(perm.importances_mean, 0.0))) or 1.0
            pairs = sorted(zip(self.engineered_feature_names, np.maximum(perm.importances_mean, 0.0) / norm), key=lambda kv: kv[1], reverse=True)
            feature_importances = {f: round(float(v), 4) for f, v in pairs[:20]}

        val_report: Dict[str, Any] = {}
        val_report_path = self.data_root / "processed" / "dataset_validation_report.json"
        if val_report_path.exists():
            with open(val_report_path, "r", encoding="utf-8") as f:
                val_report = json.load(f)

        best_metrics = models_eval[best_model_name]
        results = {
            "evaluation_timestamp": datetime.now(timezone.utc).isoformat(),
            "dataset": val_report.get("dataset_name", "CICIDS2017 (Cleaned / Unified Multi-Class Dataset)"),
            "dataset_file": val_report.get("dataset_file", "data/raw/CICIDS2017/CICIDS2017.csv"),
            "dataset_sha256": val_report.get("dataset_sha256"),
            "dataset_type": val_report.get("dataset_type", "cleaned_unified_dataset"),
            "provenance_note": val_report.get("provenance_note"),
            "total_dataset_samples": val_report.get("total_records", int(len(y_train) + len(y_val) + len(y_test))),
            "train_sample_size": int(len(y_train)),
            "validation_sample_size": int(len(y_val)),
            "test_sample_size": int(len(y_test)),
            "feature_count": val_report.get("feature_count", 78),
            "clean_features_count": val_report.get("clean_features_count", 70),
            "engineered_features_count": len(self.engineered_feature_names),
            "rfe_selected_features_count": len(self.engineered_feature_names),
            "total_classes_count": len(self.classes_),
            "classes": self.classes_,
            "attack_categories_count": len([c for c in self.classes_ if c.upper() != "BENIGN"]),
            "original_cicids2017_categories": val_report.get("original_cicids2017_categories", []),
            "extended_2026_categories": val_report.get("extended_2026_categories", []),
            "label_distribution": val_report.get("label_distribution", {}),
            "selection_policy": "Best model selected strictly by Validation (val.csv) Weighted F1 & Accuracy; test.csv evaluated once.",
            "best_model": best_model_name,
            "training_accuracy": best_metrics.get("training_accuracy"),
            "validation_accuracy": best_metrics.get("validation_accuracy"),
            "test_accuracy": best_metrics.get("test_accuracy"),
            "model_benchmarks": models_eval,
            "best_model_metrics": best_metrics,
            "feature_importances": feature_importances,
            "roc_curves": roc_curves,
            "optuna_and_cv": optuna_cv,
            "base_paper_comparison": {
                "base_paper_title": "AI-Enabled Multi-Factor Authentication Systems for Private and Public Cloud Security",
                "metrics_comparison": [
                    {
                        "metric": "Classification Accuracy (17-Class CICIDS2017)",
                        "base_paper": 92.4,
                        "ieee_baseline": 92.0,
                        "proposed_gradient_boosting": best_metrics["accuracy"],
                        "unit": "%",
                        "improvement": round(best_metrics["accuracy"] - 92.4, 2),
                    },
                    {
                        "metric": "Attack Detection Recall (Weighted)",
                        "base_paper": 84.1,
                        "ieee_baseline": 85.0,
                        "proposed_gradient_boosting": best_metrics["recall"],
                        "unit": "%",
                        "improvement": round(best_metrics["recall"] - 84.1, 2),
                    },
                    {
                        "metric": "False Positive Rate (Benign vs Attack)",
                        "base_paper": 6.8,
                        "ieee_baseline": 5.0,
                        "proposed_gradient_boosting": best_metrics["false_positive_rate"],
                        "unit": "%",
                        "reduction": round(6.8 - best_metrics["false_positive_rate"], 2),
                    },
                    {
                        "metric": "Weighted F1-Score",
                        "base_paper": 88.2,
                        "ieee_baseline": 88.0,
                        "proposed_gradient_boosting": best_metrics["f1_score"],
                        "unit": "%",
                        "improvement": round(best_metrics["f1_score"] - 88.2, 2),
                    },
                    {
                        "metric": "ROC-AUC (OvR Weighted)",
                        "base_paper": 0.915,
                        "ieee_baseline": 0.910,
                        "proposed_gradient_boosting": best_metrics["roc_auc"],
                        "unit": "score",
                        "improvement": round((best_metrics["roc_auc"] or 0.0) - 0.915, 3),
                    },
                ],
            },
        }

        eval_path = self.models_dir / "evaluation_results.json"
        with open(eval_path, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2)

        print(f"\n[MLBenchmark] Full 7-model evaluation results written to: {eval_path}", flush=True)
        return results


if __name__ == "__main__":
    benchmark = MLBasePaperBenchmark()
    benchmark.train_all_models()
