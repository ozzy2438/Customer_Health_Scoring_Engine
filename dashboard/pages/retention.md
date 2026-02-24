---
title: Cohort Retention
---

```sql retention
select * from pulse.cohort_retention
```

```sql avg_by_month
select
    months_since_start,
    round(avg(retention_rate_pct), 1) as avg_retention_pct,
    sum(active_customers) as total_active,
    sum(cohort_size) as total_cohort
from pulse.cohort_retention
group by months_since_start
order by months_since_start
```

## Average Retention by Month

<LineChart
  data={avg_by_month}
  x="months_since_start"
  y="avg_retention_pct"
  title="Avg Retention Rate by Month Since Acquisition"
  yAxisTitle="Retention %"
  xAxisTitle="Months Since Acquisition"
/>

## Retention by Cohort

<BarChart
  data={retention}
  x="cohort_month"
  y="retention_rate_pct"
  series="months_since_start"
  title="Retention % by Cohort and Month"
  type="grouped"
/>

## Full Cohort Table

<DataTable data={retention} rows=30 />
