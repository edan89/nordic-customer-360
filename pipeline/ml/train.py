"""Train the churn risk model (Random Forest), mirroring a SageMaker training job.

Tracks the run with MLflow when available; otherwise falls back to a joblib
artifact so the pipeline always runs. Maps conceptually to:
  train.py  -> SageMaker Training Job
  registry  -> SageMaker Model Registry
"""
from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from pipeline.config import PROJECT_ROOT, get_logger
from pipeline.ml.evaluate import evaluate
from pipeline.ml.features import build_feature_matrix

logger = get_logger(__name__)

MODEL_DIR = PROJECT_ROOT / "models"
MODEL_PATH = MODEL_DIR / "churn_rf.joblib"

try:  # MLflow is optional
    import mlflow
    import mlflow.sklearn

    _HAS_MLFLOW = True
except Exception:
    _HAS_MLFLOW = False


def _build_model() -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        class_weight="balanced",  # handles churn class imbalance
        random_state=42,
        n_jobs=-1,
    )


def train(df: pd.DataFrame) -> dict:
    """Train, evaluate, and persist the churn model. Returns the metrics dict."""
    x, y = build_feature_matrix(df)
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42, stratify=y
    )
    model = _build_model()

    if _HAS_MLFLOW:
        with mlflow.start_run(run_name="churn_rf_v1"):
            model.fit(x_train, y_train)
            mlflow.log_params(model.get_params())
            metrics = evaluate(model, x_test, y_test, country=df.get("country_iso"))
            mlflow.log_metrics({k: v for k, v in metrics.items() if isinstance(v, (int, float))})
            mlflow.sklearn.log_model(model, artifact_path="churn_model")
    else:
        model.fit(x_train, y_train)
        metrics = evaluate(model, x_test, y_test, country=df.get("country_iso"))

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    logger.info("Saved model -> %s | AUC=%.3f", MODEL_PATH, metrics.get("auc", float("nan")))
    return metrics


if __name__ == "__main__":
    from pipeline.warehouse import read_sql

    train(read_sql("SELECT * FROM GOLD.CUSTOMER_360"))
