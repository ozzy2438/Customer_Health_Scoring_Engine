---
title: Product Usage Insights
---

```sql customers
select * from pulse.all_customers
```

```sql by_engagement
select
    engagement_tier,
    count(*) as customer_count,
    round(avg(health_score), 1) as avg_health_score,
    round(avg(recent_dau), 1) as avg_dau,
    round(avg(avg_features_30d), 1) as avg_features,
    round(avg(arr), 0) as avg_arr
from pulse.all_customers
group by engagement_tier
order by avg_health_score desc
```

```sql by_risk
select
    risk_tier,
    round(avg(recent_dau), 1) as avg_dau,
    round(avg(avg_features_30d), 1) as avg_features,
    round(avg(tickets_30d), 1) as avg_tickets,
    round(avg(usage_trend_pct), 1) as avg_trend
from pulse.all_customers
group by risk_tier
order by case risk_tier
    when 'Critical' then 1 when 'At Risk' then 2
    when 'Monitor' then 3 when 'Healthy' then 4 end
```

## Engagement Tier Breakdown

<BarChart
  data={by_engagement}
  x="engagement_tier"
  y="customer_count"
  title="Customers by Engagement Tier"
/>

## Usage Metrics by Risk Tier

<DataTable data={by_risk} title="Usage by Risk Tier" />

## Engagement vs ARR

<ScatterPlot
  data={customers}
  x="recent_dau"
  y="arr"
  series="risk_tier"
  title="Daily Active Users vs ARR"
  xAxisTitle="Recent DAU"
  yAxisTitle="ARR ($)"
/>

## Feature Adoption vs Health Score

<ScatterPlot
  data={customers}
  x="avg_features_30d"
  y="health_score"
  series="engagement_tier"
  title="Feature Adoption vs Health Score"
  xAxisTitle="Avg Features Used (30d)"
  yAxisTitle="Health Score"
/>
