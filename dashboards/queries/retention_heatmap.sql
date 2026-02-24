-- Dashboard: Retention Heatmap
-- Visual: Heatmap — rows = cohort_month, columns = months_since_start
--         Cell value = retention_rate_pct, colour = retention_status

SELECT
    cohort_month,
    months_since_start,
    cohort_size,
    active_customers,
    retention_rate_pct,
    retention_status,
    avg_monthly_usage,

    -- Month-over-month retention change
    retention_rate_pct - LAG(retention_rate_pct) OVER (
        PARTITION BY cohort_month
        ORDER BY months_since_start
    ) AS mom_retention_delta

FROM analytics.cohort_retention
ORDER BY cohort_month, months_since_start
