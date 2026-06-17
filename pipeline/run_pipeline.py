"""End-to-end orchestrator: Bronze -> Silver -> Gold -> ML.

Runs the full medallion pipeline against the active warehouse backend
(DuckDB by default). Conceptually equivalent to a DAG; kept as a simple
sequential driver so it runs anywhere with no orchestrator dependency.
"""
from __future__ import annotations

import argparse

from pipeline.bronze import ingest as bronze
from pipeline.config import RAW_DIR, WAREHOUSE_BACKEND, get_logger
from pipeline.gold.materialise import materialise
from pipeline.silver.clean import clean_customers, clean_transactions
from pipeline.silver.load import load_customers, load_transactions

logger = get_logger("run_pipeline")


def run(skip_ml: bool = False) -> None:
    logger.info("Starting Nordic C360 pipeline (backend=%s)", WAREHOUSE_BACKEND)

    # Bronze
    cust_bronze = bronze.ingest(RAW_DIR / "BankChurners.csv")
    tx_bronze = bronze.ingest(RAW_DIR / "transactions_data.csv")

    # Silver
    n_cust = load_customers(clean_customers(cust_bronze))
    n_tx = load_transactions(clean_transactions(tx_bronze))
    logger.info("Silver loaded: %d customers, %d transactions", n_cust, n_tx)

    # Gold
    n_gold = materialise()
    logger.info("Gold C360 rows: %d", n_gold)

    # ML
    if not skip_ml:
        from pipeline.ml.predict import predict
        from pipeline.ml.train import train
        from pipeline.warehouse import read_sql

        gold_df = read_sql("SELECT * FROM GOLD.CUSTOMER_360")
        metrics = train(gold_df)
        logger.info("Model AUC=%.3f", metrics["auc"])
        predict(gold_df)

    logger.info("Pipeline complete.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-ml", action="store_true", help="Run only Bronze->Gold")
    run(skip_ml=parser.parse_args().skip_ml)
