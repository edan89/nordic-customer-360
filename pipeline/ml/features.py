"""Feature engineering for the churn model, sourced from GOLD.CUSTOMER_360."""
from __future__ import annotations

import pandas as pd

FEATURE_COLUMNS = [
    "credit_score", "age", "tenure", "balance",
    "num_of_products", "has_cr_card", "is_active_member", "estimated_salary",
    "total_transactions", "total_spend", "avg_transaction_value",
    "rolling_3m_avg_spend", "recency_days", "rfm_total_score",
    "regional_spend_decile", "high_risk_flag",
]
TARGET_COLUMN = "churn_label"


def build_feature_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Return (X, y) for training/evaluation from a Customer 360 frame."""
    out = df.copy()
    for col in FEATURE_COLUMNS:
        if col not in out.columns:
            out[col] = 0
        out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0)
    x = out[FEATURE_COLUMNS]
    y = out[TARGET_COLUMN].astype(int) if TARGET_COLUMN in out.columns else None
    return x, y


def build_inference_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Return just the feature matrix X for batch inference."""
    x, _ = build_feature_matrix(df)
    return x
