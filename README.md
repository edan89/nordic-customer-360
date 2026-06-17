# Nordic Customer 360 — Churn Intelligence Platform

![CI](https://img.shields.io/badge/CI-GitHub%20Actions-blue)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Warehouse](https://img.shields.io/badge/Warehouse-DuckDB%20%7C%20Snowflake-orange)
![Tests](https://img.shields.io/badge/tests-pytest-green)

A production-minded data engineering pipeline that consolidates fragmented Nordic banking data into a single **Customer 360** data product and flags churn risk in advance. Built with a **medallion architecture** (Bronze → Silver → Gold) and a churn ML layer following MLOps practices.

## Problem

A Nordic bank has customer data scattered across product silos (savings, loans, cards, transactions) with no unified per-customer view, so high-value customers churn without early warning. This platform unifies all signals and scores churn risk so retention can be proactive.

## What I built

```
data/raw/*.csv ──► BRONZE ──► SILVER ──► GOLD (Customer 360) ──► ML (churn risk)
                   raw,        cleaned,   RFM, rolling spend,     RandomForest,
                   Parquet     conformed, deciles, churn          MLflow, batch
                               PII-masked signals                 inference
```

- **Bronze** ingests raw CSVs unchanged, tagging provenance metadata.
- **Silver** cleans, types, deduplicates, maps geography to Nordic ISO codes, masks PII, and validates every column against a **Pandera** schema.
- **Gold** materialises `CUSTOMER_360` with RFM scores, 3-month rolling spend, regional spend deciles, and churn-signal flags — pure SQL with CTEs and window functions.
- **ML** trains a Random Forest churn classifier, emits a model card, and writes batch predictions back to the warehouse.

## Tech stack

`Python 3.11` · `pandas` · `DuckDB` / `Snowflake` (pluggable) · `Pandera` · `scikit-learn` · `MLflow` · `pytest` · `GitHub Actions`

## Key results (synthetic data)

- Churn model trained end-to-end with interpretable feature importances.
- ~5% of customers flagged high-risk; cross-sell targets identified by tenure window.
- Three Nordic markets (FI/SE/NO) with distinct spend profiles via regional deciles.

## How to run

```bash
# 1. Setup
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
cp .env.example .env                                # defaults to local DuckDB; no account needed

# 2. Generate synthetic data (or drop real Kaggle CSVs into data/raw/)
python scripts/generate_synthetic_data.py

# 3. Run the full pipeline (Bronze -> Silver -> Gold -> ML)
python -m pipeline.run_pipeline

# 4. Run tests
pytest tests/ --cov=pipeline
```

Switch to Snowflake by setting `WAREHOUSE_BACKEND=snowflake` and the `SNOWFLAKE_*` variables in `.env` (see `docs/architecture.md`).

## Project structure

```
pipeline/   bronze | silver | gold | ml  + warehouse abstraction + orchestrator
tests/      pytest suite (Bronze, Silver, Gold, ML, e2e)
notebooks/  01_eda · 02_churn_analysis · 03_model_card
docs/       architecture.md · data_dictionary.md
scripts/    generate_synthetic_data.py
.github/    workflows/ci.yml
```

## Data

Synthetic data is generated locally to match the schema of two public Kaggle datasets (Bank Customer Churn; Financial Transactions). Real CSVs can be dropped into `data/raw/` with the same column names. Raw data is **gitignored**; only 50-row test fixtures are committed.

> Geography is intentionally remapped to Nordic ISO codes (FI/SE/NO) as a portfolio framing choice — documented in `docs/data_dictionary.md`.

## Documentation

- [Architecture & engineering decisions](docs/architecture.md)
- [Data dictionary](docs/data_dictionary.md)
