/*
    Cohort Retention Analysis
    ─────────────────────────
    Shows month-over-month retention rates by customer acquisition cohort.
    Used in the "Retention Heatmap" dashboard visual.

    Rows represent cohort × months_since_start pairs.
    retention_rate_pct = active customers at month N / cohort size × 100
*/

WITH customer_first_active AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(date)) AS cohort_month
    FROM {{ ref('stg_product_usage') }}
    WHERE daily_active_users > 0
    GROUP BY customer_id
),

customer_monthly_activity AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', date)     AS activity_month,
        SUM(daily_active_users)       AS monthly_dau_total,
        COUNT(DISTINCT date)          AS active_days
    FROM {{ ref('stg_product_usage') }}
    WHERE daily_active_users > 0
    GROUP BY customer_id, DATE_TRUNC('month', date)
),

cohort_matrix AS (
    SELECT
        cfa.cohort_month,
        cma.activity_month,

        -- Months since cohort acquisition (0, 1, 2, ...)
        DATEDIFF('month', cfa.cohort_month, cma.activity_month) AS months_since_start,

        COUNT(DISTINCT cma.customer_id) AS active_customers,
        AVG(cma.monthly_dau_total)      AS avg_monthly_usage

    FROM customer_first_active cfa
    INNER JOIN customer_monthly_activity cma
        ON cfa.customer_id = cma.customer_id
    GROUP BY cfa.cohort_month, cma.activity_month
),

cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_id) AS cohort_size
    FROM customer_first_active
    GROUP BY cohort_month
)

SELECT
    cm.cohort_month,
    cm.months_since_start,
    cs.cohort_size,
    cm.active_customers,
    ROUND(cm.avg_monthly_usage, 1)             AS avg_monthly_usage,

    ROUND(
        cm.active_customers * 100.0 / cs.cohort_size, 1
    )                                          AS retention_rate_pct,

    CASE
        WHEN cm.active_customers * 100.0 / cs.cohort_size < 50 THEN 'Critical'
        WHEN cm.active_customers * 100.0 / cs.cohort_size < 70 THEN 'Warning'
        ELSE                                                         'Healthy'
    END                                        AS retention_status

FROM cohort_matrix cm
JOIN cohort_sizes cs ON cm.cohort_month = cs.cohort_month
WHERE cm.months_since_start >= 0
ORDER BY cm.cohort_month, cm.months_since_start
