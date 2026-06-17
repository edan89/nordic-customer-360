"""Silver layer — clean & conform.

Contract: Silver cleans, types, deduplicates, conforms geography to Nordic ISO
codes, and masks PII. It never aggregates (that is Gold's job).
"""
from __future__ import annotations

import hashlib

import pandas as pd

from pipeline.config import GEOGRAPHY_NORDIC_MAP, PII_HASH_SALT, get_logger

logger = get_logger(__name__)


def _hash_pii(value: object) -> str:
    """Deterministic salted SHA-256 hash for a PII field (Presidio-style mask)."""
    token = f"{PII_HASH_SALT}:{value}".encode("utf-8")
    return hashlib.sha256(token).hexdigest()[:16]


def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and conform the raw/bronze customer frame to the Silver contract."""
    out = df.copy()
    out = out.rename(
        columns={
            "CustomerId": "customer_id",
            "CreditScore": "credit_score",
            "Geography": "geography",
            "Age": "age",
            "Tenure": "tenure",
            "Balance": "balance",
            "NumOfProducts": "num_of_products",
            "HasCrCard": "has_cr_card",
            "IsActiveMember": "is_active_member",
            "EstimatedSalary": "estimated_salary",
            "Exited": "exited",
            "Surname": "surname",
        }
    )

    # Drop rows with null PK; dedupe keeping the latest by ingestion_ts if present.
    out = out.dropna(subset=["customer_id"])
    if "ingestion_ts" in out.columns:
        out = out.sort_values("ingestion_ts").drop_duplicates("customer_id", keep="last")
    else:
        out = out.drop_duplicates("customer_id", keep="last")

    # Geography -> Nordic ISO codes.
    out["country_iso"] = out["geography"].map(GEOGRAPHY_NORDIC_MAP)
    unmapped = out["country_iso"].isna().sum()
    if unmapped:
        logger.warning("Dropping %d rows with unmapped geography", unmapped)
        out = out.dropna(subset=["country_iso"])

    # PII masking: replace surname with a salted hash.
    out["surname_hash"] = out["surname"].map(_hash_pii)
    out = out.drop(columns=["surname"], errors="ignore")

    # Type coercion + null handling (fill numeric nulls with median).
    int_cols = ["customer_id", "credit_score", "age", "tenure", "num_of_products",
                "has_cr_card", "is_active_member", "exited"]
    float_cols = ["balance", "estimated_salary"]
    for col in float_cols:
        out[col] = pd.to_numeric(out[col], errors="coerce")
        out[col] = out[col].fillna(out[col].median()).astype(float).clip(lower=0)
    for col in int_cols:
        out[col] = pd.to_numeric(out[col], errors="coerce")
        out[col] = out[col].fillna(out[col].median()).round().astype(int)

    out["silver_processed_ts"] = pd.Timestamp.now()

    keep = ["customer_id", "credit_score", "country_iso", "age", "tenure", "balance",
            "num_of_products", "has_cr_card", "is_active_member", "estimated_salary",
            "exited", "surname_hash", "silver_processed_ts"]
    return out[keep].reset_index(drop=True)


def clean_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and conform the raw/bronze transaction frame to the Silver contract."""
    out = df.copy()
    out = out.dropna(subset=["client_id"])
    out["client_id"] = pd.to_numeric(out["client_id"], errors="coerce").astype("Int64")
    out = out.dropna(subset=["client_id"])
    out["client_id"] = out["client_id"].astype(int)

    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    out = out.dropna(subset=["date"])
    out["amount"] = pd.to_numeric(out["amount"], errors="coerce").fillna(0.0).clip(lower=0)
    out["merchant_category"] = out["merchant_category"].fillna("unknown").astype(str)
    out["is_fraud"] = pd.to_numeric(out["is_fraud"], errors="coerce").fillna(0).astype(int)

    if "transaction_id" not in out.columns:
        out["transaction_id"] = [f"TX{i:09d}" for i in range(len(out))]
    out["transaction_id"] = out["transaction_id"].astype(str)
    out = out.drop_duplicates("transaction_id", keep="last")

    out["silver_processed_ts"] = pd.Timestamp.now()
    keep = ["transaction_id", "client_id", "date", "amount", "merchant_category",
            "is_fraud", "silver_processed_ts"]
    return out[keep].reset_index(drop=True)
