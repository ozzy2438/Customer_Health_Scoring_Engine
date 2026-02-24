-- Dashboard: Customer Health Overview
-- Visual: Donut chart of risk tier distribution + average health score KPI

SELECT
    risk_tier,
    COUNT(*)                         AS customer_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct_of_total,
    ROUND(AVG(health_score), 1)      AS avg_health_score,
    ROUND(SUM(arr), 0)               AS total_arr,
    ROUND(AVG(usage_trend_pct), 1)   AS avg_trend_pct
FROM analytics.customer_health_score
GROUP BY risk_tier
ORDER BY
    CASE risk_tier
        WHEN 'Critical' THEN 1
        WHEN 'At Risk'  THEN 2
        WHEN 'Monitor'  THEN 3
        WHEN 'Healthy'  THEN 4
    END
