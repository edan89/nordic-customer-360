-- ===========================================================================
-- Nordic Customer 360 — Snowflake setup
-- Run this once in a Snowflake worksheet, then set WAREHOUSE_BACKEND=snowflake
-- and the SNOWFLAKE_* variables in your .env before running the pipeline.
-- ===========================================================================

-- 1. Database + one schema per medallion layer ------------------------------
CREATE DATABASE IF NOT EXISTS NORDIC_C360;
USE DATABASE NORDIC_C360;

CREATE SCHEMA IF NOT EXISTS BRONZE;
CREATE SCHEMA IF NOT EXISTS SILVER;
CREATE SCHEMA IF NOT EXISTS GOLD;

-- 2. Virtual warehouse (auto-suspends after 60s to conserve credits) --------
CREATE WAREHOUSE IF NOT EXISTS COMPUTE_WH
    WAREHOUSE_SIZE = 'X-SMALL'
    AUTO_SUSPEND   = 60
    AUTO_RESUME    = TRUE
    INITIALLY_SUSPENDED = TRUE;

-- 3. Silver staging tables (Gold + predictions are created at runtime) ------
CREATE TABLE IF NOT EXISTS SILVER.CUSTOMERS (
    customer_id         INT          NOT NULL,
    credit_score        INT,
    country_iso         VARCHAR(2),
    age                 INT,
    tenure              INT,
    balance             FLOAT,
    num_of_products     INT,
    has_cr_card         INT,
    is_active_member    INT,
    estimated_salary    FLOAT,
    exited              INT,
    surname_hash        VARCHAR(32),
    silver_processed_ts TIMESTAMP_NTZ
);

CREATE TABLE IF NOT EXISTS SILVER.TRANSACTIONS (
    transaction_id      VARCHAR(50),
    client_id           INT,
    date                DATE,
    amount              FLOAT,
    merchant_category   VARCHAR(100),
    is_fraud            INT,
    silver_processed_ts TIMESTAMP_NTZ
);

-- Created automatically by the pipeline at runtime:
--   GOLD.CUSTOMER_360       (pipeline/gold/materialise.py)
--   GOLD.CHURN_PREDICTIONS  (pipeline/ml/predict.py)
