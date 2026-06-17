"""Shared pytest fixtures backed by the committed 50-row data fixtures."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
import pytest

from pipeline.gold.materialise import load_query
from pipeline.silver.clean import clean_customers, clean_transactions

FIXTURES = Path(__file__).resolve().parent.parent / "data" / "fixtures"


@pytest.fixture
def sample_customers() -> pd.DataFrame:
    return pd.read_csv(FIXTURES / "customers_fixture.csv")


@pytest.fixture
def sample_transactions() -> pd.DataFrame:
    return pd.read_csv(FIXTURES / "transactions_fixture.csv")


@pytest.fixture
def gold_df(sample_customers, sample_transactions) -> pd.DataFrame:
    """Build a Customer 360 frame in-memory via DuckDB from the fixtures."""
    cust = clean_customers(sample_customers)
    tx = clean_transactions(sample_transactions)
    con = duckdb.connect(":memory:")
    con.execute("CREATE SCHEMA SILVER")
    con.register("c", cust)
    con.register("t", tx)
    con.execute("CREATE TABLE SILVER.CUSTOMERS AS SELECT * FROM c")
    con.execute("CREATE TABLE SILVER.TRANSACTIONS AS SELECT * FROM t")
    # Force the DuckDB dialect query regardless of env during tests.
    sql = (Path(__file__).resolve().parent.parent
           / "pipeline" / "gold" / "customer_360_duckdb.sql").read_text().strip().rstrip(";")
    return con.execute(sql).fetchdf()
