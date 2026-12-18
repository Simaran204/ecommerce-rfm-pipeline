-- ============================================================
-- 1. Populate customer_rfm_scores (Idempotent: safe to re-run)
-- ============================================================
WITH reference_date AS (
    -- Anchor recency to the latest order date in the dataset
    SELECT MAX(order_date) AS max_date
    FROM fact_orders
),
customer_metrics AS (
    SELECT
        o.customer_id,
        (r.max_date - MAX(o.order_date)) AS recency_days,
        COUNT(DISTINCT o.order_id)       AS frequency_count,
        ROUND(SUM(o.total_amount), 2)    AS monetary_value
    FROM fact_orders o
    CROSS JOIN reference_date r
    WHERE o.status = 'completed'
      AND o.total_amount > 0
    GROUP BY o.customer_id, r.max_date
),
rfm_scores AS (
    SELECT
        customer_id,
        recency_days,
        frequency_count,
        monetary_value,
        -- Lower recency_days = more recent = score 5
        NTILE(5) OVER (ORDER BY recency_days DESC)    AS r_score,
        NTILE(5) OVER (ORDER BY frequency_count ASC)  AS f_score,
        NTILE(5) OVER (ORDER BY monetary_value ASC)   AS m_score
    FROM customer_metrics
)
INSERT INTO customer_rfm_scores (
    customer_id,
    recency_days,
    frequency_count,
    monetary_value,
    r_score,
    f_score,
    m_score,
    rfm_segment,
    is_churned,
    calculated_at
)
SELECT
    customer_id,
    recency_days,
    frequency_count,
    monetary_value,
    r_score,
    f_score,
    m_score,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3                  THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2                  THEN 'Potential Loyalist'
        WHEN r_score <= 2 AND f_score >= 3                  THEN 'At Risk'
        WHEN recency_days > 180                             THEN 'Churned'
        ELSE 'Needs Attention'
    END AS rfm_segment,
    (recency_days > 180) AS is_churned,
    CURRENT_TIMESTAMP
FROM rfm_scores
ON CONFLICT (customer_id) DO UPDATE SET
    recency_days    = EXCLUDED.recency_days,
    frequency_count = EXCLUDED.frequency_count,
    monetary_value  = EXCLUDED.monetary_value,
    r_score         = EXCLUDED.r_score,
    f_score         = EXCLUDED.f_score,
    m_score         = EXCLUDED.m_score,
    rfm_segment     = EXCLUDED.rfm_segment,
    is_churned      = EXCLUDED.is_churned,
    calculated_at   = CURRENT_TIMESTAMP;

-- ============================================================
-- 2. Business Summary: Customers & Revenue by RFM Segment
-- ============================================================
SELECT
    rfm_segment,
    COUNT(*)                                                          AS customer_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)                AS pct_customers,
    ROUND(SUM(monetary_value), 2)                                     AS total_revenue,
    ROUND(AVG(recency_days), 1)                                       AS avg_recency_days,
    ROUND(AVG(monetary_value), 2)                                     AS avg_spend
FROM customer_rfm_scores
GROUP BY rfm_segment
ORDER BY total_revenue DESC;