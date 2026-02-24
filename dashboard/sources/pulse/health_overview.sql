select
    risk_tier,
    count(*) as customer_count,
    round(count(*) * 100.0 / sum(count(*)) over (), 1) as pct_of_total,
    round(avg(health_score), 1) as avg_health_score,
    round(sum(arr), 0) as total_arr,
    round(avg(usage_trend_pct), 1) as avg_trend_pct
from analytics.customer_health_score
group by risk_tier
order by
    case risk_tier
        when 'Critical' then 1
        when 'At Risk'  then 2
        when 'Monitor'  then 3
        when 'Healthy'  then 4
    end
