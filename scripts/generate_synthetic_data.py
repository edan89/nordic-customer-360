"""Generate synthetic Nordic banking data matching the project's expected schema.

Produces two CSVs in data/raw/ that mirror the Kaggle datasets referenced in the
project plan, so the pipeline runs end-to-end without external downloads:

  - BankChurners.csv      (~customers, churn label)
  - transactions_data.csv (~transactions, behavioral signals)

Real Kaggle data can be dropped into data/raw/ later with the same column names.

Usage:
    python scripts/generate_synthetic_data.py --customers 10000 --avg-tx 25 --seed 42
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "data" / "fixtures"

# Raw geography uses the original Kaggle labels; the Silver layer remaps to Nordic.
GEOGRAPHIES = ["France", "Germany", "Spain"]
MERCHANT_CATEGORIES = [
    "groceries", "restaurants", "travel", "utilities", "entertainment",
    "fuel", "electronics", "healthcare", "clothing", "transfers",
]


def generate_customers(n: int, rng: np.random.Generator) -> pd.DataFrame:
    """Generate a synthetic customer table with a realistic ~20% churn rate."""
    credit_score = rng.integers(350, 850, n)
    geography = rng.choice(GEOGRAPHIES, n, p=[0.5, 0.25, 0.25])
    age = rng.integers(18, 92, n)
    tenure = rng.integers(0, 11, n)
    balance = np.round(rng.gamma(2.0, 30000, n), 2)
    balance[rng.random(n) < 0.25] = 0.0  # quarter have zero balance
    num_products = rng.choice([1, 2, 3, 4], n, p=[0.5, 0.35, 0.12, 0.03])
    has_cr_card = rng.choice([0, 1], n, p=[0.3, 0.7])
    is_active = rng.choice([0, 1], n, p=[0.48, 0.52])
    salary = np.round(rng.uniform(20000, 200000, n), 2)

    # Churn probability driven by the same signals the model will learn.
    logit = (
        -1.6
        + 0.9 * (is_active == 0)
        + 0.6 * (num_products == 1)
        + 0.5 * (balance < 5000)
        + 0.4 * (tenure < 2)
        + 0.3 * (age > 60)
        - 0.3 * (has_cr_card == 1)
    )
    prob = 1 / (1 + np.exp(-logit))
    exited = (rng.random(n) < prob).astype(int)

    return pd.DataFrame(
        {
            "CustomerId": np.arange(10_000_001, 10_000_001 + n),
            "Surname": [f"Customer_{i:06d}" for i in range(n)],
            "CreditScore": credit_score,
            "Geography": geography,
            "Age": age,
            "Tenure": tenure,
            "Balance": balance,
            "NumOfProducts": num_products,
            "HasCrCard": has_cr_card,
            "IsActiveMember": is_active,
            "EstimatedSalary": salary,
            "Exited": exited,
        }
    )


def generate_transactions(
    customers: pd.DataFrame, avg_tx: int, rng: np.random.Generator
) -> pd.DataFrame:
    """Generate a transaction table keyed by client_id == CustomerId."""
    counts = rng.poisson(avg_tx, len(customers)).clip(min=1)
    client_ids = np.repeat(customers["CustomerId"].to_numpy(), counts)
    total = len(client_ids)

    start = np.datetime64("2024-01-01")
    day_offsets = rng.integers(0, 540, total)  # ~18 months
    dates = start + day_offsets.astype("timedelta64[D]")

    amount = np.round(np.abs(rng.normal(80, 120, total)) + 1.0, 2)
    category = rng.choice(MERCHANT_CATEGORIES, total)
    is_fraud = (rng.random(total) < 0.005).astype(int)

    df = pd.DataFrame(
        {
            "transaction_id": [f"TX{i:09d}" for i in range(total)],
            "client_id": client_ids,
            "date": pd.to_datetime(dates),
            "amount": amount,
            "merchant_category": category,
            "is_fraud": is_fraud,
        }
    )
    return df.sort_values(["client_id", "date"]).reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--customers", type=int, default=10_000)
    parser.add_argument("--avg-tx", type=int, default=25)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    rng = np.random.default_rng(args.seed)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

    customers = generate_customers(args.customers, rng)
    transactions = generate_transactions(customers, args.avg_tx, rng)

    customers.to_csv(RAW_DIR / "BankChurners.csv", index=False)
    transactions.to_csv(RAW_DIR / "transactions_data.csv", index=False)

    # Committed 50-row fixtures for fast, deterministic unit tests.
    fx_cust = customers.head(50).copy()
    fx_ids = set(fx_cust["CustomerId"])
    fx_tx = transactions[transactions["client_id"].isin(fx_ids)].head(500).copy()
    fx_cust.to_csv(FIXTURES_DIR / "customers_fixture.csv", index=False)
    fx_tx.to_csv(FIXTURES_DIR / "transactions_fixture.csv", index=False)

    print(
        f"Wrote {len(customers):,} customers (churn rate "
        f"{customers['Exited'].mean():.1%}) and {len(transactions):,} transactions."
    )
    print(f"Fixtures: {len(fx_cust)} customers, {len(fx_tx)} transactions.")


if __name__ == "__main__":
    main()
