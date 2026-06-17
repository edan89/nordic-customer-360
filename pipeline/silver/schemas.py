"""Pandera schemas — the data contracts enforced at the Silver layer."""
from __future__ import annotations

import pandera.pandas as pa

silver_customer_schema = pa.DataFrameSchema(
    {
        "customer_id": pa.Column(int, nullable=False, unique=True),
        "credit_score": pa.Column(int, pa.Check.between(300, 850)),
        "country_iso": pa.Column(str, pa.Check.isin(["FI", "SE", "NO"])),
        "age": pa.Column(int, pa.Check.between(18, 100)),
        "tenure": pa.Column(int, pa.Check.ge(0)),
        "balance": pa.Column(float, pa.Check.ge(0)),
        "num_of_products": pa.Column(int, pa.Check.between(1, 4)),
        "has_cr_card": pa.Column(int, pa.Check.isin([0, 1])),
        "is_active_member": pa.Column(int, pa.Check.isin([0, 1])),
        "estimated_salary": pa.Column(float, pa.Check.ge(0)),
        "exited": pa.Column(int, pa.Check.isin([0, 1])),
        "surname_hash": pa.Column(str, nullable=False),
        "silver_processed_ts": pa.Column("datetime64[ns]", nullable=False),
    },
    strict=False,
    coerce=True,
)

silver_transaction_schema = pa.DataFrameSchema(
    {
        "transaction_id": pa.Column(str, nullable=False),
        "client_id": pa.Column(int, nullable=False),
        "date": pa.Column("datetime64[ns]", nullable=False),
        "amount": pa.Column(float, pa.Check.ge(0)),
        "merchant_category": pa.Column(str, nullable=False),
        "is_fraud": pa.Column(int, pa.Check.isin([0, 1])),
        "silver_processed_ts": pa.Column("datetime64[ns]", nullable=False),
    },
    strict=False,
    coerce=True,
)
