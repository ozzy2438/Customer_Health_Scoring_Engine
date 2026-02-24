---
title: Pulse — Customer Intelligence Platform
---

```sql kpis
select
    count(*) as total_customers,
    round(avg(health_score), 1) as avg_health_score,
    round(sum(arr) / 1000000.0, 2) as total_arr_m,
    count(case when risk_tier in ('At Risk', 'Critical') then 1 end) as at_risk_count
from analytics.customer_health_score
```

<BigValue
  data={kpis}
  value="total_customers"
  title="Total Customers"
/>

<BigValue
  data={kpis}
  value="avg_health_score"
  title="Avg Health Score"
/>

<BigValue
  data={kpis}
  value="total_arr_m"
  title="Total ARR ($M)"
/>

<BigValue
  data={kpis}
  value="at_risk_count"
  title="At Risk / Critical"
/>

---

## Risk Tier Breakdown

```sql tier_dist
select * from pulse.health_overview
```

<BarChart
  data={tier_dist}
  x="risk_tier"
  y="customer_count"
  title="Customers by Risk Tier"
/>

<DataTable data={tier_dist} title="Risk Tier Summary" />

---

## All Customers

```sql customers
select * from pulse.all_customers
```

<DataTable
  data={customers}
  search=true
  rows=20
/>
