/*
    Revenue Waterfall
    ─────────────────
    Monthly ARR by deal close date, enriched with customer health score.
    Shows revenue distribution across cohorts and deal stage labels.
*/

WITH deal_monthly AS (
    SELECT
        DATE_TRUNC('month', d.close_date)  AS cohort_month,
        d.deal_stage_label,
        COUNT(DISTINCT d.customer_id)      AS customer_count,
        SUM(d.deal_amount)                 AS total_arr,
        AVG(d.deal_amount)                 AS avg_arr,
        ROUND(AVG(h.health_score), 1)      AS avg_health_score,

        CASE
            WHEN d.deal_stage = 'closedwon'  THEN 'Won'
            WHEN d.deal_stage = 'closedlost' THEN 'Lost'
            ELSE                                   'Pipeline'
        END                                AS revenue_movement

    FROM {{ ref('stg_hubspot_deals') }} d
    LEFT JOIN {{ ref('customer_health_score') }} h
        ON d.customer_id = h.customer_id
    GROUP BY
        DATE_TRUNC('month', d.close_date),
        d.deal_stage_label,
        d.deal_stage
)

SELECT
    cohort_month,
    revenue_movement,
    deal_stage_label,
    customer_count,
    ROUND(total_arr, 0)        AS total_arr,
    ROUND(avg_arr, 0)          AS avg_arr,
    avg_health_score,

    -- Running total won ARR
    SUM(CASE WHEN revenue_movement = 'Won' THEN total_arr ELSE 0 END)
        OVER (ORDER BY cohort_month)  AS cumulative_won_arr

FROM deal_monthly
ORDER BY cohort_month, revenue_movement
