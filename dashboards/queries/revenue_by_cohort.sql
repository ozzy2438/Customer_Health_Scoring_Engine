-- Dashboard: Revenue Waterfall
-- Visual: Stacked bar chart of ARR movements by month

SELECT
    snapshot_month,
    revenue_movement,
    customer_count,
    total_arr,
    net_arr_change,
    avg_health_score,

    -- Running total ARR (useful for cumulative area chart)
    SUM(total_arr) OVER (
        ORDER BY snapshot_month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_arr

FROM analytics.revenue_waterfall
ORDER BY snapshot_month, revenue_movement
