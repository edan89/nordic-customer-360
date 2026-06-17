# Architecture

The platform follows a **medallion architecture** (Bronze → Silver → Gold) with an ML layer on top. Each layer has a strict contract so any layer can be reprocessed independently when upstream changes.

```
 data/raw/*.csv ──► BRONZE ──► SILVER ──► GOLD (Customer 360) ──► ML (churn risk)
                    (Parquet)  (cleaned,   (RFM, rolling spend,    (RandomForest,
                               conformed,   deciles, churn          MLflow, batch
                               PII-masked)  signals)                inference)
```

## Layer contracts

| Layer | Responsibility | Never does | Output |
|---|---|---|---|
| **Bronze** | Read raw CSV exactly as-is, tag provenance (`ingestion_ts`, `source_file`, `partition_date`), persist as partitioned Parquet | Transform business values | `data/bronze/` |
| **Silver** | Null handling, type coercion, dedup, geography → Nordic ISO, PII masking, Pandera validation | Aggregate | `SILVER.CUSTOMERS`, `SILVER.TRANSACTIONS` |
| **Gold** | RFM scores, 3-month rolling spend, regional spend deciles, churn signal flags — SQL with CTEs + window functions | Re-ingest raw | `GOLD.CUSTOMER_360` |
| **ML** | Feature engineering, Random Forest training, evaluation + model card, batch inference | — | `GOLD.CHURN_PREDICTIONS`, model artifact |

## Engineering decisions

**Why medallion?** Clear separation of concerns. Bronze preserves an immutable raw copy (Hive/Cloudera landing-zone pattern); Silver owns data quality; Gold owns business logic. A bug in business logic never forces a re-ingest.

**Why a pluggable warehouse?** The pipeline runs on **DuckDB** locally (zero setup, fully reproducible) and on **Snowflake** in a cloud setting — selected by the `WAREHOUSE_BACKEND` environment variable. The Gold SQL exists in both Snowflake and DuckDB dialects. Gold aggregations are SQL-expressible and latency is non-critical, so a SQL warehouse is cheaper and more maintainable than a Spark cluster for this workload.

**Why Random Forest?** Interpretable feature importances, handles class imbalance via `class_weight="balanced"`, and needs no deep learning at this data scale. The model card documents the precision/recall trade-off explicitly.

## SageMaker conceptual mapping

| Local implementation | AWS SageMaker equivalent |
|---|---|
| `pipeline/ml/train.py` | Training Job |
| MLflow run / model registry | Model Registry |
| `pipeline/ml/predict.py` | Batch Transform |
| `mlruns/` directory | S3 model-artifact bucket |
| GitHub Actions CI | SageMaker Pipelines |
