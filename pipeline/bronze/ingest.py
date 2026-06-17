"""Bronze layer — raw ingestion.

Contract: Bronze never transforms business data. It reads source files exactly
as they arrive, tags them with provenance metadata, and persists them as
Parquet partitioned by ingestion date. This mirrors a Hive/Cloudera landing
zone where raw data is preserved for reprocessing.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from pipeline.config import BRONZE_DIR, RAW_DIR, get_logger

logger = get_logger(__name__)

# Expected raw columns per source (schema-presence check, not transformation).
EXPECTED_COLUMNS = {
    "BankChurners.csv": [
        "CustomerId", "CreditScore", "Geography", "Age", "Tenure", "Balance",
        "NumOfProducts", "HasCrCard", "IsActiveMember", "EstimatedSalary", "Exited",
    ],
    "transactions_data.csv": [
        "client_id", "date", "amount", "merchant_category", "is_fraud",
    ],
}

# Primary-key column per source, used for the non-null PK check.
PRIMARY_KEY = {"BankChurners.csv": "CustomerId", "transactions_data.csv": "client_id"}


class DataSource:
    """Factory abstraction over raw source formats (CSV today; JSON/API later)."""

    def __init__(self, filepath: str | Path):
        self.filepath = Path(filepath)
        self.name = self.filepath.name

    def read(self) -> pd.DataFrame:
        suffix = self.filepath.suffix.lower()
        if suffix == ".csv":
            return read_raw_csv(self.filepath)
        if suffix == ".json":
            return pd.read_json(self.filepath)
        raise ValueError(f"Unsupported source format: {suffix}")


def read_raw_csv(filepath: str | Path) -> pd.DataFrame:
    """Read a raw CSV file and return a DataFrame. Raises on empty files."""
    df = pd.read_csv(filepath)
    if df.empty:
        raise ValueError(f"Source file is empty: {filepath}")
    return df


def validate_schema(df: pd.DataFrame, source_file: str) -> None:
    """Raise if expected columns are missing or the PK column has nulls."""
    expected = EXPECTED_COLUMNS.get(source_file)
    if expected is not None:
        missing = set(expected) - set(df.columns)
        if missing:
            raise ValueError(f"{source_file} missing expected columns: {sorted(missing)}")
    pk = PRIMARY_KEY.get(source_file)
    if pk and df[pk].isna().any():
        raise ValueError(f"{source_file} has null values in primary key '{pk}'")


def add_metadata(df: pd.DataFrame, source_file: str) -> pd.DataFrame:
    """Add ingestion_ts, source_file, and partition_date provenance columns."""
    now = datetime.now(timezone.utc)
    out = df.copy()
    out["ingestion_ts"] = now
    out["source_file"] = source_file
    out["partition_date"] = now.date().isoformat()
    return out


def write_parquet(df: pd.DataFrame, output_path: str | Path, partition_cols: list[str]) -> None:
    """Write a DataFrame to partitioned Parquet."""
    output_path = Path(output_path)
    output_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(output_path, partition_cols=partition_cols, index=False)


def ingest(source_path: str | Path, output_dir: str | Path | None = None) -> pd.DataFrame:
    """Orchestrate full bronze ingestion for one source file.

    Returns the metadata-tagged DataFrame (also written to Parquet).
    """
    source = DataSource(source_path)
    df = source.read()
    validate_schema(df, source.name)
    tagged = add_metadata(df, source.name)

    out_dir = Path(output_dir) if output_dir else BRONZE_DIR / source.filepath.stem
    write_parquet(tagged, out_dir, partition_cols=["partition_date"])
    logger.info("Bronze ingested %s: %d rows -> %s", source.name, len(tagged), out_dir)
    return tagged


def ingest_customers(df: pd.DataFrame) -> pd.DataFrame:
    """In-memory bronze ingestion for customers (used by unit tests)."""
    validate_schema(df, "BankChurners.csv")
    out = add_metadata(df, "BankChurners.csv")
    return out.rename(columns={"CustomerId": "customer_id"})


def ingest_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """In-memory bronze ingestion for transactions (used by unit tests)."""
    validate_schema(df, "transactions_data.csv")
    return add_metadata(df, "transactions_data.csv")


def main() -> None:
    ingest(RAW_DIR / "BankChurners.csv")
    ingest(RAW_DIR / "transactions_data.csv")


if __name__ == "__main__":
    main()
