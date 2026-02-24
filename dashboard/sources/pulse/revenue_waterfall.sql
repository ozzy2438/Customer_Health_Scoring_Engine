select
    strftime(cohort_month, '%Y-%m') as month,
    revenue_movement,
    deal_stage_label,
    customer_count,
    total_arr,
    avg_arr,
    avg_health_score,
    cumulative_won_arr
from analytics.revenue_waterfall
order by cohort_month, revenue_movement
