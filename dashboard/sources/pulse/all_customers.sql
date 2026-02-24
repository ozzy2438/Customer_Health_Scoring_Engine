select
    customer_id,
    risk_tier,
    health_score,
    round(recent_dau, 1) as recent_dau,
    round(avg_features_30d, 1) as avg_features_30d,
    tickets_30d,
    round(usage_trend_pct, 1) as usage_trend_pct,
    round(arr, 0) as arr,
    case
        when recent_dau >= 20 and avg_features_30d >= 10 then 'Power User'
        when recent_dau >= 10                            then 'Active'
        when recent_dau >= 5                             then 'Casual'
        else                                                  'Dormant'
    end as engagement_tier
from analytics.customer_health_score
order by health_score desc
