"""Silver layer tests: Pandera contract, Nordic geography, dedup, PII masking."""
from pipeline.silver.clean import clean_customers, clean_transactions
from pipeline.silver.schemas import silver_customer_schema, silver_transaction_schema


def test_pandera_customer_schema_passes(sample_customers):
    silver_customer_schema.validate(clean_customers(sample_customers))


def test_pandera_transaction_schema_passes(sample_transactions):
    silver_transaction_schema.validate(clean_transactions(sample_transactions))


def test_geography_mapped_to_nordic(sample_customers):
    cleaned = clean_customers(sample_customers)
    assert set(cleaned["country_iso"]).issubset({"FI", "SE", "NO"})


def test_no_duplicate_customer_ids(sample_customers):
    cleaned = clean_customers(sample_customers)
    assert cleaned["customer_id"].nunique() == len(cleaned)


def test_pii_surname_masked(sample_customers):
    cleaned = clean_customers(sample_customers)
    assert "surname" not in cleaned.columns
    assert "surname_hash" in cleaned.columns
    assert cleaned["surname_hash"].str.len().eq(16).all()
