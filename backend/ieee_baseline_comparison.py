"""
IEEE and Base Paper Baseline Comparison Module
Compares Proposed Adaptive Zero Trust Framework against Base Paper published figures
strictly using measured evaluation_results.json outputs (never fabricated fallbacks).
"""

import json
from pathlib import Path
from typing import Optional, Dict, Any, List


class IEEEBaselineComparison:
    """Benchmark comparisons against IEEE standards and the Base Paper"""

    def __init__(self, db_connect_func, models_dir: Optional[str] = None):
        self.db_connect = db_connect_func
        self.models_dir = Path(models_dir) if models_dir else Path(__file__).resolve().parent / "models"

    def _load_eval_results(self) -> Dict[str, Any]:
        eval_path = self.models_dir / "evaluation_results.json"
        if eval_path.exists():
            try:
                with open(eval_path, "r") as f:
                    return json.load(f)
            except Exception as e:
                print(f"[IEEEBaselineComparison] Error reading evaluation_results.json: {e}")
        return {}

    async def get_comparison_report(self) -> Dict[str, Any]:
        """Generate comparative report from real evaluation_results.json or return Insufficient evaluation data."""
        eval_data = self._load_eval_results()
        best_metrics = eval_data.get("best_model_metrics") or {}

        acc = best_metrics.get("accuracy")
        rec = best_metrics.get("recall")
        fpr = best_metrics.get("false_positive_rate")
        f1 = best_metrics.get("f1_score")
        latency_ms = best_metrics.get("latency_ms")

        if any(v is None for v in (acc, rec, fpr, f1, latency_ms)):
            return {
                "status": "Insufficient evaluation data",
                "evaluated": False,
                "title": "IEEE & Base Paper Comparative Evaluation",
                "base_paper": "AI-Enabled Multi-Factor Authentication (MFA) Systems for Private and Public Cloud Security",
                "proposed_project": "Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security",
                "best_model_used": None,
                "dataset": None,
                "average_improvement_percent": None,
                "compliance_status": "INSUFFICIENT_EVALUATION_DATA",
                "evaluation_date": eval_data.get("evaluation_timestamp"),
                "metrics_comparison": [],
                "message": "Insufficient evaluation data. Run model evaluation pipeline before comparing against baselines.",
            }

        comparison_metrics = {
            "authentication_accuracy": {
                "name": "Classification Accuracy (CICIDS2017 Test Split)",
                "base_paper": 92.4,
                "ieee_baseline": 92.0,
                "proposed_framework": float(acc),
                "unit": "%",
                "higher_is_better": True,
                "description": "Measured accuracy on held-out CICIDS2017 test split against published base paper figure",
            },
            "unauthorized_detection_rate": {
                "name": "Unauthorized Access Detection (Recall)",
                "base_paper": 84.1,
                "ieee_baseline": 85.0,
                "proposed_framework": float(rec),
                "unit": "%",
                "higher_is_better": True,
                "description": "Measured recall on held-out test split against published base paper figure",
            },
            "false_positive_rate": {
                "name": "False Positive Rate (FPR)",
                "base_paper": 6.8,
                "ieee_baseline": 5.0,
                "proposed_framework": float(fpr),
                "unit": "%",
                "higher_is_better": False,
                "description": "Measured false positive rate on held-out test split",
            },
            "decision_response_time": {
                "name": "Model Inference Latency (Test Batch Avg)",
                "base_paper": 85.0,
                "ieee_baseline": 150.0,
                "proposed_framework": float(latency_ms),
                "unit": "ms",
                "higher_is_better": False,
                "description": "Measured per-sample model prediction latency in isolated benchmark",
            },
            "f1_score": {
                "name": "F1-Score",
                "base_paper": 88.2,
                "ieee_baseline": 88.0,
                "proposed_framework": float(f1),
                "unit": "%",
                "higher_is_better": True,
                "description": "Measured harmonic mean of precision and recall on test split",
            },
        }

        comparisons: List[Dict[str, Any]] = []
        for key, m in comparison_metrics.items():
            base = m["base_paper"]
            ours = m["proposed_framework"]

            if m["higher_is_better"]:
                imp = ((ours - base) / base * 100.0) if base > 0 else 0.0
                meets = ours >= base
            else:
                imp = ((base - ours) / base * 100.0) if base > 0 else 0.0
                meets = ours <= base

            comparisons.append({
                "metric_key": key,
                "metric_name": m["name"],
                "base_paper_value": m["base_paper"],
                "ieee_baseline": m["ieee_baseline"],
                "proposed_value": m["proposed_framework"],
                "unit": m["unit"],
                "improvement_percent": round(imp, 1),
                "status": "EXCEEDS_BENCHMARK" if meets else "BELOW_BENCHMARK",
                "description": m["description"],
            })

        avg_improvement = sum(c["improvement_percent"] for c in comparisons) / len(comparisons)

        return {
            "status": "EVALUATED",
            "evaluated": True,
            "title": "IEEE & Base Paper Comparative Evaluation",
            "base_paper": "AI-Enabled Multi-Factor Authentication (MFA) Systems for Private and Public Cloud Security",
            "proposed_project": "Adaptive Zero Trust-AI Framework for Continuous Multi-Factor Authentication in Hybrid Cloud Security",
            "best_model_used": eval_data.get("best_model"),
            "dataset": eval_data.get("dataset"),
            "dataset_type": eval_data.get("dataset_type", "cleaned_unified_dataset"),
            "average_improvement_percent": round(avg_improvement, 1),
            "compliance_status": "EVALUATED",
            "evaluation_date": eval_data.get("evaluation_timestamp"),
            "metrics_comparison": comparisons,
        }
