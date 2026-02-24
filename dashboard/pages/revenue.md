---
title: Revenue Waterfall
---

```sql waterfall
select * from pulse.revenue_waterfall
```

```sql won_by_month
select
    month,
    sum(total_arr) as won_arr,
    sum(customer_count) as won_customers,
    round(avg(avg_health_score), 1) as avg_health
from pulse.revenue_waterfall
where revenue_movement = 'Won'
group by month
order by month
```

```sql by_movement
select
    revenue_movement,
    sum(customer_count) as total_customers,
    round(sum(total_arr), 0) as total_arr,
    round(avg(avg_arr), 0) as avg_deal_size
from pulse.revenue_waterfall
group by revenue_movement
order by total_arr desc
```

## Won ARR by Month

<BarChart
  data={won_by_month}
  x="month"
  y="won_arr"
  title="Monthly Closed-Won ARR"
/>

## Cumulative Won ARR

```sql cumulative
select month, max(cumulative_won_arr) as cumulative_arr
from pulse.revenue_waterfall
where revenue_movement = 'Won'
group by month
order by month
```

<LineChart
  data={cumulative}
  x="month"
  y="cumulative_arr"
  title="Cumulative Won ARR"
/>

## Summary by Movement Type

<DataTable data={by_movement} />

## Full Detail

<DataTable data={waterfall} rows=20 />
