"""Silver layer — load to the warehouse with schema validation.

Validates each frame against its Pandera contract, then writes to the SILVER
schema in the active warehouse (DuckDB locally, Snowflake when configured).
"""
from __future__ import annotations

import pandas as pd

from pipeline.config import get_logger
from pipeline.silver.schemas import silver_customer_schema, silver_transaction_schema
from pipeline.warehouse import write_table

logger = get_logger(__name__)


def validate_customers(df: pd.DataFrame) -> pd.DataFrame:
    """Validate the cleaned customer frame against the Silver contract."""
    return silver_customer_schema.validate(df)


def validate_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """Validate the cleaned transaction frame against the Silver contract."""
    return silver_transaction_schema.validate(df)


def load_customers(df: pd.DataFrame) -> int:
    validate_customers(df)
    return write_table(df, "SILVER", "CUSTOMERS")


def load_transactions(df: pd.DataFrame) -> int:
    validate_transactions(df)
    return write_table(df, "SILVER", "TRANSACTIONS")
