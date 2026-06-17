"""Warehouse abstraction: DuckDB (local default) or Snowflake (env-gated).

Keeps the rest of the pipeline backend-agnostic. DuckDB lets the whole project
run end-to-end with zero external accounts; Snowflake is enabled by setting
WAREHOUSE_BACKEND=snowflake and providing credentials via environment variables.
"""
from __future__ import annotations

import os
from contextlib import contextmanager

import pandas as pd

from pipeline.config import DUCKDB_PATH, WAREHOUSE_BACKEND, get_logger

logger = get_logger(__name__)


# --------------------------------------------------------------------------- #
# DuckDB backend
# --------------------------------------------------------------------------- #
@contextmanager
def _duckdb_conn():
    import duckdb

    conn = duckdb.connect(DUCKDB_PATH)
    try:
        yield conn
    finally:
        conn.close()


def _duckdb_write(df: pd.DataFrame, schema: str, table: str) -> int:
    with _duckdb_conn() as conn:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        conn.register("_df", df)
        conn.execute(f"CREATE OR REPLACE TABLE {schema}.{table} AS SELECT * FROM _df")
        conn.unregister("_df")
        n = conn.execute(f"SELECT COUNT(*) FROM {schema}.{table}").fetchone()[0]
    return int(n)


def _duckdb_execute(sql: str) -> None:
    with _duckdb_conn() as conn:
        conn.execute(sql)


def _duckdb_read(sql: str) -> pd.DataFrame:
    with _duckdb_conn() as conn:
        return conn.execute(sql).fetchdf()


# --------------------------------------------------------------------------- #
# Snowflake backend (credentials from environment only)
# --------------------------------------------------------------------------- #
def _snowflake_conn():
    import snowflake.connector  # imported lazily so DuckDB users need no install

    required = ["SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PASSWORD"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        raise RuntimeError(f"Missing Snowflake env vars: {missing}")
    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        password=os.environ["SNOWFLAKE_PASSWORD"],
        database=os.environ.get("SNOWFLAKE_DATABASE", "NORDIC_C360"),
        schema=os.environ.get("SNOWFLAKE_SCHEMA", "PUBLIC"),
        warehouse=os.environ.get("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
        role=os.environ.get("SNOWFLAKE_ROLE", "SYSADMIN"),
    )


def _snowflake_write(df: pd.DataFrame, schema: str, table: str) -> int:
    from snowflake.connector.pandas_tools import write_pandas

    conn = _snowflake_conn()
    try:
        conn.cursor().execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        success, _, nrows, _ = write_pandas(
            conn, df, table.upper(), schema=schema.upper(), auto_create_table=True, overwrite=True
        )
        if not success:
            raise RuntimeError(f"write_pandas failed for {schema}.{table}")
    finally:
        conn.close()
    return int(nrows)


def _snowflake_execute(sql: str) -> None:
    conn = _snowflake_conn()
    try:
        conn.cursor().execute(sql)
    finally:
        conn.close()


def _snowflake_read(sql: str) -> pd.DataFrame:
    conn = _snowflake_conn()
    try:
        return conn.cursor().execute(sql).fetch_pandas_all()
    finally:
        conn.close()


# --------------------------------------------------------------------------- #
# Public, backend-agnostic API
# --------------------------------------------------------------------------- #
def write_table(df: pd.DataFrame, schema: str, table: str) -> int:
    """Write a DataFrame to <schema>.<table>, returning the row count."""
    backend = WAREHOUSE_BACKEND
    n = _snowflake_write(df, schema, table) if backend == "snowflake" else _duckdb_write(df, schema, table)
    logger.info("[%s] wrote %d rows to %s.%s", backend, n, schema, table)
    return n


def execute(sql: str) -> None:
    """Execute a SQL statement against the active backend."""
    (_snowflake_execute if WAREHOUSE_BACKEND == "snowflake" else _duckdb_execute)(sql)


def read_sql(sql: str) -> pd.DataFrame:
    """Run a query and return the result as a DataFrame."""
    return _snowflake_read(sql) if WAREHOUSE_BACKEND == "snowflake" else _duckdb_read(sql)
