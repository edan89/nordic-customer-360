"""Gold layer — materialise the Customer 360 data product.

Reads the dialect-appropriate SQL file and creates GOLD.CUSTOMER_360 in the
active warehouse. Contract: Gold aggregates from Silver only; it never re-ingests
raw data.
"""
from __future__ import annotations

from pathlib import Path

from pipeline.config import WAREHOUSE_BACKEND, get_logger
from pipeline.warehouse import execute, read_sql

logger = get_logger(__name__)

SQL_DIR = Path(__file__).resolve().parent


def _sql_path() -> Path:
    name = "customer_360_duckdb.sql" if WAREHOUSE_BACKEND == "duckdb" else "customer_360.sql"
    return SQL_DIR / name


def load_query() -> str:
    """Return the Customer 360 SELECT for the active backend (no trailing ';')."""
    return _sql_path().read_text(encoding="utf-8").strip().rstrip(";")


def materialise() -> int:
    """Build GOLD.CUSTOMER_360 and return its row count."""
    select_sql = load_query()
    execute("CREATE SCHEMA IF NOT EXISTS GOLD")
    execute(f"CREATE OR REPLACE TABLE GOLD.CUSTOMER_360 AS ({select_sql})")
    n = int(read_sql("SELECT COUNT(*) AS n FROM GOLD.CUSTOMER_360").iloc[0]["n"])
    logger.info("Materialised GOLD.CUSTOMER_360: %d rows", n)
    return n


if __name__ == "__main__":
    materialise()
