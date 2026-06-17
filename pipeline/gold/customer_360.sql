-- pipeline/gold/customer_360.sql  (Snowflake dialect)
-- Customer 360 data product: RFM, rolling spend, product holding, churn signals.

WITH transaction_agg AS (
    SELECT
        client_id,
        COUNT(*)                                   AS total_transactions,
        SUM(amount)                                AS total_spend,
        AVG(amount)                                AS avg_transaction_value,
        MAX(date)                                  AS last_transaction_date,
        COUNT(CASE WHEN is_fraud = 1 THEN 1 END)   AS fraud_flag_count
    FROM SILVER.TRANSACTIONS
    GROUP BY client_id
),

rolling_avg AS (
    SELECT
        client_id, date, amount,
        AVG(amount) OVER (
            PARTITION BY client_id ORDER BY date
            ROWS BETWEEN 89 PRECEDING AND CURRENT ROW
        ) AS rolling_3m_avg_spend
    FROM SILVER.TRANSACTIONS
),

latest_rolling AS (
    SELECT client_id, rolling_3m_avg_spend FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY client_id ORDER BY date DESC) AS rn
        FROM rolling_avg
    ) WHERE rn = 1
),

rfm AS (
    SELECT
        client_id,
        DATEDIFF('day', MAX(date), CURRENT_DATE())               AS recency_days,
        COUNT(*)                                                  AS frequency,
        SUM(amount)                                               AS monetary,
        NTILE(5) OVER (ORDER BY DATEDIFF('day', MAX(date), CURRENT_DATE()) ASC) AS recency_score,
        NTILE(5) OVER (ORDER BY COUNT(*) DESC)                    AS frequency_score,
        NTILE(5) OVER (ORDER BY SUM(amount) DESC)                 AS monetary_score
    FROM SILVER.TRANSACTIONS
    GROUP BY client_id
),

spend_decile AS (
    SELECT
        c.customer_id, c.country_iso,
        NTILE(10) OVER (PARTITION BY c.country_iso ORDER BY t.total_spend DESC) AS regional_spend_decile
    FROM SILVER.CUSTOMERS c
    JOIN transaction_agg t ON c.customer_id = t.client_id
),

churn_signals AS (
    SELECT
        customer_id,
        CASE WHEN balance < 5000 AND is_active_member = 0 AND tenure < 2 THEN 1 ELSE 0 END AS high_risk_flag,
        CASE WHEN num_of_products = 1 AND tenure < 1.5 THEN 1 ELSE 0 END                   AS cross_sell_opportunity
    FROM SILVER.CUSTOMERS
)

SELECT
    c.customer_id, c.credit_score, c.country_iso, c.age, c.tenure, c.balance,
    c.num_of_products, c.has_cr_card, c.is_active_member, c.estimated_salary,
    c.exited AS churn_label,
    COALESCE(t.total_transactions, 0)    AS total_transactions,
    COALESCE(t.total_spend, 0)           AS total_spend,
    COALESCE(t.avg_transaction_value, 0) AS avg_transaction_value,
    t.last_transaction_date,
    COALESCE(t.fraud_flag_count, 0)      AS fraud_flag_count,
    COALESCE(r.rolling_3m_avg_spend, 0)  AS rolling_3m_avg_spend,
    COALESCE(rfm.recency_days, 999)      AS recency_days,
    COALESCE(rfm.recency_score, 1)       AS recency_score,
    COALESCE(rfm.frequency_score, 1)     AS frequency_score,
    COALESCE(rfm.monetary_score, 1)      AS monetary_score,
    COALESCE(rfm.recency_score + rfm.frequency_score + rfm.monetary_score, 3) AS rfm_total_score,
    sd.regional_spend_decile,
    cs.high_risk_flag, cs.cross_sell_opportunity,
    CURRENT_TIMESTAMP() AS gold_processed_ts
FROM SILVER.CUSTOMERS c
LEFT JOIN transaction_agg t  ON c.customer_id = t.client_id
LEFT JOIN latest_rolling  r  ON c.customer_id = r.client_id
LEFT JOIN rfm                ON c.customer_id = rfm.client_id
LEFT JOIN spend_decile    sd ON c.customer_id = sd.customer_id
LEFT JOIN churn_signals   cs ON c.customer_id = cs.customer_id;
