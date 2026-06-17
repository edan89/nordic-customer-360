"""Central configuration and path resolution for the Nordic C360 pipeline.

Reads configuration from environment variables (loaded from a local .env if
present). Never hardcode secrets here — values come from the environment.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # python-dotenv optional at runtime
    pass

# ---- Project paths ----
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
FIXTURES_DIR = DATA_DIR / "fixtures"
DOCS_DIR = PROJECT_ROOT / "docs"

# ---- Warehouse backend selection ----
WAREHOUSE_BACKEND = os.environ.get("WAREHOUSE_BACKEND", "duckdb").lower()
DUCKDB_PATH = os.environ.get("DUCKDB_PATH", str(PROJECT_ROOT / "warehouse.duckdb"))

# ---- Nordic geography mapping (synthetic, documented in data_dictionary.md) ----
GEOGRAPHY_NORDIC_MAP = {
    "France": "FI",   # Finland
    "Germany": "SE",  # Sweden
    "Spain": "NO",    # Norway
}
VALID_COUNTRY_ISO = ["FI", "SE", "NO"]

# ---- PII hashing ----
PII_HASH_SALT = os.environ.get("PII_HASH_SALT", "change_me_local_dev_salt")


def get_logger(name: str) -> logging.Logger:
    """Return a configured structured logger (idempotent)."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)-7s | %(name)s | %(message)s")
        )
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
