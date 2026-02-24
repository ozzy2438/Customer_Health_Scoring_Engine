# Pulse — SaaS Customer Health & Revenue Intelligence Platform

> Built an end-to-end data platform that ingests HubSpot CRM data via REST API, transforms it through a production-grade dbt pipeline, scores 200 customers on a composite health index, and writes enriched signals back into HubSpot — so Customer Success can act on churn risk without ever opening a dashboard.

**Stack:** Python · dbt · DuckDB · Apache Airflow · Evidence.dev · HubSpot REST API

---

## The Problem

Most data teams build dashboards that sit unused. Customer Success reps live in their CRM — not in BI tools. The insight-to-action loop breaks down because data and workflows are in different systems.

**Pulse closes that loop:** compute health scores from product usage data, then write them back directly into the CRM record where CS already works.

---

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────────┐
│  HubSpot    │────▶│  Python      │────▶│  DuckDB      │────▶│  dbt Pipeline    │
│  CRM API    │     │  Ingestion   │     │  (raw layer) │     │  staging → marts │
│  (REST)     │     │  + Synthetic │     │  36k rows    │     │  7 models        │
└─────────────┘     │  Generator   │     └──────────────┘     └────────┬─────────┘
                    └──────────────┘                                    │
┌─────────────┐     ┌──────────────┐     ┌──────────────┐              │
│  HubSpot    │◀────│  Reverse ETL │◀────│  Analytics   │◀─────────────┘
│  health_    │     │  Batch PATCH │     │  Layer       │
│  score ✓   │     │              │     │  DuckDB      │
└─────────────┘     └──────────────┘     └──────┬───────┘
                                                 │
                                          ┌──────▼────────┐
                                          │  Evidence.dev  │
                                          │  4-page BI     │
                                          │  Dashboard     │
                                          └───────────────┘
```

**Daily Airflow DAG:**

```text
[extract HubSpot] ─┐
                   ├──▶ [dbt run] ──▶ [dbt test] ──▶ [reverse ETL] ──▶ [Slack alert]
[extract usage]   ─┘
```

---

## Results

| Metric | Value |
|--------|-------|
| Customers scored | 200 |
| Usage records processed | 36,000 (200 × 180 days) |
| dbt models | 7 (4 staging views + 3 analytics tables) |
| Automated data quality tests | 22 |
| At-risk accounts identified | 81 (40.5% of total) |
| Critical churn risk | 18 accounts (9%) · $240k ARR at risk |
| Dashboard pages | 4 (Health · Revenue · Retention · Usage) |

---

## Health Score Model

Each customer receives a **0–100 composite score** built from four weighted pillars using production SQL:

```sql
-- customer_health_score.sql
ROUND(
    GREATEST(0, LEAST(100,
        -- Usage Intensity (40%) — how active vs. peers
        (PERCENT_RANK() OVER (ORDER BY recent_dau) * 40) +

        -- Feature Adoption (25%) — breadth of product usage
        (PERCENT_RANK() OVER (ORDER BY avg_features_30d) * 25) +

        -- Trend Momentum (20%) — growing or declining?
        (CASE
            WHEN current_period_dau > previous_period_dau       THEN 20
            WHEN current_period_dau > previous_period_dau * 0.8 THEN 10
            ELSE 0
        END) +

        -- Support Burden inverse (15%) — fewer tickets = healthier
        ((1 - PERCENT_RANK() OVER (ORDER BY tickets_30d)) * 15)
    ))
, 0) AS health_score
```

Risk tiers: **Healthy** (≥75) · **Monitor** (50–74) · **At Risk** (25–49) · **Critical** (<25)

---

## Key SQL Techniques

| Model | Techniques Used |
|-------|----------------|
| `stg_product_usage` | Rolling window averages: `AVG() OVER (ROWS BETWEEN 29 PRECEDING AND CURRENT ROW)` |
| `customer_health_score` | `PERCENT_RANK()`, `CROSS JOIN` for relative date anchoring, `GREATEST/LEAST` for score bounding |
| `revenue_waterfall` | `LAG()` for period-over-period ARR comparison, `SUM() OVER (ORDER BY)` for cumulative ARR |
| `cohort_retention` | `DATEDIFF('month', ...)` for cohort matrix, retention rate as `active / cohort_size × 100` |

---

## Reverse ETL — Why It Matters

Most data projects stop at the dashboard. Pulse goes one step further:

```python
# reverse_etl/hubspot_writer.py
batch_payload = {
    "inputs": [
        {
            "id": str(row["hubspot_company_id"]),
            "properties": {
                "health_score":    str(row["health_score"]),
                "risk_tier":       row["risk_tier"],
                "usage_trend_pct": str(row["usage_trend_pct"]),
            }
        }
        for _, row in df.iterrows()
    ]
}
# Batch PATCH → 200 company records updated in HubSpot
```

CS reps see `health_score`, `risk_tier`, and `usage_trend_pct` directly on the HubSpot company record. No BI tool, no context switching.

---

## Production-Grade Details

**API Client** — proactive rate limiting + exponential backoff retry:

```python
# Sliding window: sleep before hitting HubSpot's 100 req/10s limit
if len(self._call_timestamps) >= self.RATE_LIMIT_CALLS - 5:
    time.sleep(...)  # pre-emptive, not reactive
```

**Data Quality** — 22 automated dbt tests that gate the pipeline:

```yaml
- name: health_score
  tests:
    - accepted_range: { min_value: 0, max_value: 100 }
- name: risk_tier
  tests:
    - accepted_values:
        values: ["Healthy", "Monitor", "At Risk", "Critical"]
```

**Monitoring** — 3-layer alerting via Slack webhook:

- Data freshness (error if >24h stale)
- Volume anomaly (warn if <50 records)
- Failure rate (error if >5% records fail)

---

## Dashboard

Built with [Evidence.dev](https://evidence.dev) — SQL-native BI that compiles to static HTML.

| Page | Audience | Visuals |
|------|----------|---------|
| Customer Health Overview | Customer Success | Risk tier bar chart · health score distribution · searchable customer table |
| Revenue Waterfall | Finance / Leadership | Monthly won ARR bar · cumulative ARR line · deal stage breakdown |
| Cohort Retention | Product | Retention rate by cohort · month-over-month delta |
| Product Usage Insights | Product | DAU vs ARR scatter · feature adoption vs health score |

---

## Quick Start

```bash
# Clone and configure
git clone <repo>
cp .env.example .env
# Add HUBSPOT_ACCESS_TOKEN (optional — runs with synthetic data without it)

# Run everything with one command
make demo
# → Seeds 36,000 usage records
# → Runs 7 dbt models
# → Runs 22 data quality tests
# → Dashboard at http://localhost:3000
# → dbt docs at http://localhost:8081
```

---

## Project Structure

```text
├── ingestion/
│   ├── hubspot_client.py          # REST API client: rate limiting + retry
│   ├── hubspot_extractor.py       # HubSpot CRM extraction (companies, deals, contacts)
│   ├── product_usage_generator.py # Synthetic SaaS telemetry — 4 health profiles
│   └── loader.py                  # DataFrame → DuckDB raw layer
│
├── models/
│   ├── staging/                   # Clean + rename raw sources (views)
│   │   ├── stg_hubspot_deals.sql
│   │   ├── stg_product_usage.sql  # 7d + 30d rolling window metrics
│   │   └── sources.yml
│   └── marts/                     # Business logic (materialized tables)
│       ├── customer_health_score.sql  # PERCENT_RANK composite score
│       ├── revenue_waterfall.sql      # LAG-based ARR movement
│       └── cohort_retention.sql       # DATEDIFF retention matrix
│
├── reverse_etl/
│   └── hubspot_writer.py          # Batch PATCH → HubSpot company records
│
├── orchestration/dags/
│   └── pulse_pipeline.py          # Airflow DAG — daily 06:00 UTC
│
├── monitoring/
│   └── pipeline_monitor.py        # Freshness + volume + failure → Slack
│
├── dashboard/                     # Evidence.dev BI (4 pages)
├── config/settings.py             # Pydantic Settings — type-safe config
├── docker-compose.yml             # Full stack: Postgres + Airflow + dbt
└── Makefile                       # make demo runs everything
```
