select
    strftime(cohort_month, '%Y-%m') as cohort_month,
    months_since_start,
    cohort_size,
    active_customers,
    retention_rate_pct,
    retention_status
from analytics.cohort_retention
where months_since_start <= 5
order by cohort_month, months_since_start
