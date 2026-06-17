# Data Dictionary — `GOLD.CUSTOMER_360`

One row per customer. Built by `pipeline/gold/customer_360.sql` from the Silver layer.

> **Synthetic note:** Raw geography labels (`France`, `Germany`, `Spain`) are deliberately remapped to Nordic ISO codes (`FI`, `SE`, `NO`) in the Silver layer to make the project context-authentic. This is a portfolio framing choice, not real geographic data.

| Column | Type | Source | Definition | Example |
|---|---|---|---|---|
| customer_id | INT | Silver | Unique customer identifier (primary key). | 10000042 |
| credit_score | INT | Silver | Credit score, 300–850. | 712 |
| country_iso | VARCHAR(2) | Silver (mapped) | Nordic country: FI, SE, or NO. | FI |
| age | INT | Silver | Customer age in years. | 47 |
| tenure | INT | Silver | Years as a customer. | 5 |
| balance | FLOAT | Silver | Account balance (EUR). | 24180.55 |
| num_of_products | INT | Silver | Count of products held (1–4). | 2 |
| has_cr_card | INT | Silver | 1 if the customer holds a credit card. | 1 |
| is_active_member | INT | Silver | 1 if active in the last period. | 0 |
| estimated_salary | FLOAT | Silver | Estimated annual salary (EUR). | 88200.00 |
| churn_label | INT | Silver | Ground-truth label: 1 if the customer churned. | 0 |
| total_transactions | INT | Gold (agg) | Lifetime transaction count. | 31 |
| total_spend | FLOAT | Gold (agg) | Lifetime total spend (EUR). | 2480.10 |
| avg_transaction_value | FLOAT | Gold (agg) | Mean transaction amount (EUR). | 80.00 |
| last_transaction_date | DATE | Gold (agg) | Date of most recent transaction. | 2025-05-30 |
| fraud_flag_count | INT | Gold (agg) | Number of transactions flagged as fraud. | 0 |
| rolling_3m_avg_spend | FLOAT | Gold (window) | Most recent 90-row rolling average spend. | 78.42 |
| recency_days | INT | Gold (RFM) | Days since last transaction. | 18 |
| recency_score | INT | Gold (RFM) | Recency quintile (NTILE 1–5; 5 = most recent). | 4 |
| frequency_score | INT | Gold (RFM) | Frequency quintile (1–5; 5 = most frequent). | 3 |
| monetary_score | INT | Gold (RFM) | Monetary quintile (1–5; 5 = highest spend). | 5 |
| rfm_total_score | INT | Gold (computed) | Sum of R+F+M scores (3–15). Higher = more valuable. | 12 |
| regional_spend_decile | INT | Gold (window) | Spend decile within country_iso (NTILE 1–10). | 2 |
| high_risk_flag | INT | Gold (computed) | 1 if balance < 5000 AND inactive AND tenure < 2. Churn intervention trigger. | 0 |
| cross_sell_opportunity | INT | Gold (computed) | 1 if single-product AND tenure < 18 months. | 1 |
| gold_processed_ts | TIMESTAMP | Gold (metadata) | When this row was materialised. | 2026-06-17 18:26:03 |

## `GOLD.CHURN_PREDICTIONS`

| Column | Type | Definition |
|---|---|---|
| customer_id | INT | Customer identifier. |
| churn_probability | FLOAT | Model-predicted probability of churn (0–1). |
| churn_predicted | INT | 1 if `churn_probability >= 0.70`. |
| scored_ts | TIMESTAMP | When the prediction was generated. |
