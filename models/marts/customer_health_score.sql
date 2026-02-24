/*
    Customer Health Score
    ─────────────────────
    Composite 0–100 score per customer, built from four pillars:
      - Usage Intensity (40%)  : recent daily active users vs. cohort peers
      - Feature Adoption (25%) : breadth of product features used
      - Trend Momentum (20%)   : current 30-day DAU vs. prior 30-day DAU
      - Support Burden (15%)   : inverse of support ticket volume

    Uses MAX(date) from usage data as the reference date so the model
    works correctly regardless of when it is run relative to the data.

    Risk tiers: Healthy (75+) | Monitor (50–74) | At Risk (25–49) | Critical (<25)
*/

-- Use the latest date in the data as the reference point (not CURRENT_DATE)
-- so the model is always relative to the data, not the wall clock.
WITH ref AS (
    SELECT MAX(date) AS ref_date FROM {{ ref('stg_product_usage') }}
),

current_metrics AS (
    SELECT
        pu.customer_id,
        MAX(pu.date)                                                                   AS snapshot_date,
        AVG(CASE WHEN pu.date >= r.ref_date - INTERVAL '7 days'  THEN pu.dau_7d_avg END)    AS recent_dau,
        AVG(CASE WHEN pu.date >= r.ref_date - INTERVAL '30 days' THEN pu.features_used END) AS avg_features_30d,
        SUM(CASE WHEN pu.date >= r.ref_date - INTERVAL '30 days' THEN pu.support_tickets END) AS tickets_30d
    FROM {{ ref('stg_product_usage') }} pu
    CROSS JOIN ref r
    GROUP BY pu.customer_id
),

usage_trend AS (
    -- Compare last 30 days vs. previous 30 days
    SELECT
        pu.customer_id,
        AVG(CASE WHEN pu.date >= r.ref_date - INTERVAL '30 days'
                 THEN pu.daily_active_users END)                       AS current_period_dau,
        AVG(CASE WHEN pu.date BETWEEN r.ref_date - INTERVAL '60 days'
                              AND     r.ref_date - INTERVAL '31 days'
                 THEN pu.daily_active_users END)                       AS previous_period_dau
    FROM {{ ref('stg_product_usage') }} pu
    CROSS JOIN ref r
    GROUP BY pu.customer_id
),

deal_info AS (
    SELECT
        customer_id,
        deal_amount                            AS arr,
        deal_stage,
        deal_stage_label,
        close_date,
        DATE_TRUNC('month', close_date)        AS cohort_month
    FROM {{ ref('stg_hubspot_deals') }}
    WHERE deal_stage = 'closedwon'
),

health_pre_score AS (
    SELECT
        cm.customer_id,
        di.arr,
        di.cohort_month,
        di.deal_stage,
        di.deal_stage_label,
        cm.snapshot_date,
        cm.recent_dau,
        cm.avg_features_30d,
        cm.tickets_30d,

        ROUND(
            (ut.current_period_dau - ut.previous_period_dau)
            / NULLIF(ut.previous_period_dau, 0) * 100,
            1
        )                                      AS usage_trend_pct,

        ut.current_period_dau,
        ut.previous_period_dau,

        -- Percentile ranks (used in score below)
        PERCENT_RANK() OVER (ORDER BY cm.recent_dau)       AS pct_rank_dau,
        PERCENT_RANK() OVER (ORDER BY cm.avg_features_30d) AS pct_rank_features,
        PERCENT_RANK() OVER (ORDER BY cm.tickets_30d)      AS pct_rank_tickets

    FROM current_metrics cm
    JOIN usage_trend ut ON cm.customer_id = ut.customer_id
    LEFT JOIN deal_info di ON cm.customer_id = di.customer_id
),

health_scored AS (
    SELECT
        customer_id,
        arr,
        cohort_month,
        deal_stage,
        deal_stage_label,
        snapshot_date,
        recent_dau,
        avg_features_30d,
        tickets_30d,
        usage_trend_pct,

        -- COMPOSITE HEALTH SCORE (0–100)
        ROUND(
            GREATEST(0, LEAST(100,
                -- Usage intensity (40% weight)
                (pct_rank_dau * 40) +

                -- Feature adoption (25% weight)
                (pct_rank_features * 25) +

                -- Trend momentum (20% weight)
                (CASE
                    WHEN current_period_dau > previous_period_dau             THEN 20
                    WHEN current_period_dau > previous_period_dau * 0.8       THEN 10
                    ELSE 0
                END) +

                -- Support burden inverse (15% weight)
                ((1 - pct_rank_tickets) * 15)
            ))
        , 0)                               AS health_score

    FROM health_pre_score
),

final AS (
    SELECT
        *,
        CASE
            WHEN health_score >= 75 THEN 'Healthy'
            WHEN health_score >= 50 THEN 'Monitor'
            WHEN health_score >= 25 THEN 'At Risk'
            ELSE                         'Critical'
        END AS risk_tier
    FROM health_scored
)

SELECT * FROM final
