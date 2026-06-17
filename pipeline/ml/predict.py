"""Batch inference — mirrors a SageMaker Batch Transform job.

Loads the trained model, scores GOLD.CUSTOMER_360, and writes
GOLD.CHURN_PREDICTIONS back to the warehouse.
"""
from __future__ import annotations

import joblib
import pandas as pd

from pipeline.config import get_logger
from pipeline.ml.features import build_inference_matrix
from pipeline.ml.train import MODEL_PATH
from pipeline.warehouse import read_sql, write_table

logger = get_logger(__name__)


def predict(df: pd.DataFrame | None = None, threshold: float = 0.7) -> pd.DataFrame:
    """Score customers and persist predictions. Returns the predictions frame."""
    if df is None:
        df = read_sql("SELECT * FROM GOLD.CUSTOMER_360")
    model = joblib.load(MODEL_PATH)
    x = build_inference_matrix(df)

    out = df[["customer_id"]].copy()
    out["churn_probability"] = model.predict_proba(x)[:, 1]
    out["churn_predicted"] = (out["churn_probability"] >= threshold).astype(int)
    out["scored_ts"] = pd.Timestamp.now()

    write_table(out, "GOLD", "CHURN_PREDICTIONS")
    logger.info("Scored %d customers; %d flagged (>= %.2f)",
                len(out), int(out["churn_predicted"].sum()), threshold)
    return out


if __name__ == "__main__":
    predict()
