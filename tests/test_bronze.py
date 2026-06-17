"""Bronze layer tests: provenance metadata, row preservation, PK integrity."""
from pipeline.bronze.ingest import ingest_customers, validate_schema


def test_row_count_preserved(sample_customers):
    result = ingest_customers(sample_customers)
    assert len(result) == len(sample_customers)


def test_ingestion_ts_non_null(sample_customers):
    result = ingest_customers(sample_customers)
    assert result["ingestion_ts"].notna().all()


def test_customer_id_non_null(sample_customers):
    result = ingest_customers(sample_customers)
    assert result["customer_id"].notna().all()


def test_metadata_columns_added(sample_customers):
    result = ingest_customers(sample_customers)
    assert {"ingestion_ts", "source_file", "partition_date"}.issubset(result.columns)


def test_schema_validation_raises_on_missing_pk(sample_customers):
    bad = sample_customers.drop(columns=["CustomerId"])
    import pytest

    with pytest.raises(ValueError):
        validate_schema(bad, "BankChurners.csv")
