# Pulse — Data Dictionary

## `analytics.customer_health_score`

| Column | Type | Description |
|--------|------|-------------|
| `customer_id` | INTEGER | HubSpot company ID (PK) |
| `arr` | DECIMAL | Annual Recurring Revenue from closed-won deal |
| `cohort_month` | DATE | Month of first closed-won deal |
| `deal_stage` | VARCHAR | Raw HubSpot deal stage |
| `deal_stage_label` | VARCHAR | Human-readable stage label |
| `snapshot_date` | DATE | Latest date in usage data |
| `recent_dau` | FLOAT | Avg DAU over last 7 days |
| `avg_features_30d` | FLOAT | Avg features used per day over last 30 days |
| `tickets_30d` | INTEGER | Support tickets raised in last 30 days |
| `usage_trend_pct` | FLOAT | % change: current 30d DAU vs prior 30d DAU |
| `health_score` | FLOAT | Composite score 0–100 |
| `risk_tier` | VARCHAR | Healthy / Monitor / At Risk / Critical |

---

## `analytics.revenue_waterfall`

| Column | Type | Description |
|--------|------|-------------|
| `snapshot_month` | DATE | Month of measurement |
| `revenue_movement` | VARCHAR | New / Expansion / Contraction / Churned / Retained |
| `customer_count` | INTEGER | Customers in this movement category |
| `total_arr` | DECIMAL | Total ARR for this category |
| `net_arr_change` | DECIMAL | ARR delta vs prior month |
| `avg_health_score` | FLOAT | Average health score for the cohort |

---

## `analytics.cohort_retention`

| Column | Type | Description |
|--------|------|-------------|
| `cohort_month` | DATE | Month when customers first became active |
| `months_since_start` | INTEGER | Months elapsed since cohort start (0, 1, 2 …) |
| `cohort_size` | INTEGER | Number of customers in the cohort |
| `active_customers` | INTEGER | Customers still active at this month |
| `avg_monthly_usage` | FLOAT | Average monthly DAU total for active customers |
| `retention_rate_pct` | FLOAT | active_customers / cohort_size × 100 |
| `retention_status` | VARCHAR | Healthy (≥70%) / Warning (50–69%) / Critical (<50%) |

---

## `raw.product_usage`

| Column | Type | Description |
|--------|------|-------------|
| `customer_id` | INTEGER | Links to HubSpot company ID |
| `date` | DATE | Date of measurement |
| `daily_active_users` | INTEGER | Unique users active that day |
| `features_used` | INTEGER | Number of distinct features used |
| `api_calls` | INTEGER | Total API calls made |
| `support_tickets` | INTEGER | Support tickets opened |
| `_loaded_at` | TIMESTAMP | Ingestion timestamp |
