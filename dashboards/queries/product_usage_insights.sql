-- Dashboard: Product Usage Insights
-- Visual: Feature adoption bar, DAU trend line, engagement scatter

SELECT
    chs.customer_id,
    chs.risk_tier,
    chs.health_score,
    chs.recent_dau,
    chs.avg_features_30d,
    chs.tickets_30d,
    chs.usage_trend_pct,
    chs.arr,
    chs.cohort_month,

    -- Engagement tier for scatter colouring
    CASE
        WHEN chs.recent_dau >= 20 AND chs.avg_features_30d >= 10 THEN 'Power User'
        WHEN chs.recent_dau >= 10                                 THEN 'Active'
        WHEN chs.recent_dau >= 5                                  THEN 'Casual'
        ELSE                                                           'Dormant'
    END AS engagement_tier

FROM analytics.customer_health_score chs
ORDER BY chs.health_score DESC
