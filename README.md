# Nordic Customer 360 — Churn Intelligence Platform

![CI](https://github.com/edan89/nordic-customer-360/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Warehouse](https://img.shields.io/badge/Warehouse-DuckDB%20%7C%20Snowflake-orange)
![Tests](https://img.shields.io/badge/tests-19%20passing-brightgreen)

A production-minded data engineering pipeline that consolidates fragmented Nordic banking data into a single **Customer 360** data product and flags churn risk in advance. Built with a **medallion architecture** (Bronze → Silver → Gold) plus a churn ML layer following MLOps practices.

> **Runs in ~2 minutes on any machine — no cloud account, no API keys, no data download.** The default backend is local DuckDB and synthetic data is generated on the fly. Snowflake is a one-flag switch when you want the cloud path.

## Problem

A Nordic bank has customer data scattered across product silos (savings, loans, cards, transactions) with no unified per-customer view, so high-value customers churn without early warning. This platform unifies all signals and scores churn risk so retention can be proactive.

## What I built

```
data/raw/*.csv ──► BRONZE ──► SILVER ──► GOLD (Customer 360) ──► ML (churn risk)
                   raw,        cleaned,   RFM, rolling spend,     RandomForest,
                   Parquet     conformed, deciles, churn          MLflow, batch
                               PII-masked signals                 inference
```

- **Bronze** ingests raw CSVs unchanged, tagging provenance metadata (Hive-landing-zone pattern).
- **Silver** cleans, types, deduplicates, maps geography to Nordic ISO codes, **masks PII**, and validates every column against a **Pandera** contract.
- **Gold** materialises `CUSTOMER_360` with RFM scores, 3-month rolling spend, regional spend deciles, and churn-signal flags — pure SQL with CTEs and window functions.
- **ML** trains a Random Forest churn classifier, emits a model card, and writes batch predictions back to the warehouse.

## Tech stack

`Python 3.11` · `pandas` · `DuckDB` / `Snowflake` (pluggable) · `Pandera` · `scikit-learn` · `MLflow` · `pytest` · `GitHub Actions`

---

## Quickstart (local, ~2 min)

```bash
git clone https://github.com/edan89/nordic-customer-360.git
cd nordic-customer-360

python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt && pip install -e .

cp .env.example .env                  # defaults to local DuckDB — nothing to edit

python scripts/generate_synthetic_data.py    # creates data/raw/*.csv
python -m pipeline.run_pipeline               # Bronze -> Silver -> Gold -> ML
```

Expected tail of the run:

```
Materialised GOLD.CUSTOMER_360: 10000 rows
Model AUC=0.67
Scored 10000 customers; ~500 flagged (>= 0.70)
```

`make setup && make data && make run` does the same via the Makefile.

## Testing & CI

```bash
pytest tests/ --cov=pipeline        # 19 tests across Bronze, Silver, Gold, ML, e2e
```

Every transform has a test and every layer schema has a Pandera validator. Tests run on **committed 50-row fixtures** (in `data/fixtures/`) — fast, deterministic, no warehouse needed. **GitHub Actions** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs the full suite with coverage on every push and PR.

## Deploy to Snowflake (optional cloud path)

1. Run [`docs/snowflake_setup.sql`](docs/snowflake_setup.sql) once in a Snowflake worksheet (creates the database, schemas, warehouse, and Silver tables).
2. In `.env`, set `WAREHOUSE_BACKEND=snowflake` and fill in the `SNOWFLAKE_*` variables.
3. `python -m pipeline.run_pipeline` — the same code now loads Silver, material