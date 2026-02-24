# Pulse — SaaS Customer Health & Revenue Intelligence Platform

> **End-to-end data platform** that ingests HubSpot CRM + SaaS product usage,
> computes customer health scores via a dbt pipeline, surfaces insights in a BI
> dashboard, and writes enriched data back to HubSpot — so Customer Success can
> act without leaving their CRM.

---

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌─────────────────┐
│  HubSpot    │────▶│  Python      │────▶│  DuckDB /    │────▶│  dbt Models     │
│  CRM API    │     │  Ingestion   │     │  Postgres    │     │  Staging →      │
│  (REST)     │     │  Scripts     │     │  (raw layer) │     │  Marts          │
└─────────────┘     └──────────────┘     └──────────────┘     └────────┬────────┘
                                                                        │
┌─────────────┐     ┌──────────────┐     ┌──────────────┐              │
│  HubSpot    │◀────│  Reverse ETL │◀────│  Analytics   │◀─────────────┘
│  (enriched) │     │  Writer      │     │  Layer       │
└─────────────┘     └──────────────┘     └──────┬───────┘
                                                 │
                                          ┌──────▼───────┐
                                          │  BI Dashboard │
                                          │  (4 pages)    │
                                          └──────────────┘
```

---

## Quick Start (single command)

```bash
cp .env.example .env
# Optionally add your HUBSPOT_ACCESS_TOKEN — leave blank to run with synthetic data
make demo
```

Open **http://localhost:8080** (user: `admin` / password: `admin`) to see the Airflow UI.

---

## Project Structure

```
pulse-customer-intelligence/
├── dbt_project.yml              # dbt project config
├── profiles.yml                 # DuckDB (dev) + Postgres (prod) targets
├── packages.yml                 # dbt-utils dependency
├── requirements.txt
├── docker-compose.yml
├── Dockerfile.dbt
├── Makefile
├── .env.example
│
├── config/
│   └── settings.py              # Pydantic Settings — type-safe config
│
├── ingestion/
│   ├── hubspot_client.py        # Production API client: retry + rate limiting
│   ├── hubspot_extractor.py     # Extract companies, deals, contacts
│   ├── product_usage_generator.py  # Synthetic SaaS telemetry (200 customers × 180 days)
│   └── loader.py                # Load DataFrames → DuckDB raw layer
│
├── models/
│   ├── staging/
│   │   ├── sources.yml          # Source freshness checks
│   │   ├── stg_hubspot_companies.sql
│   │   ├── stg_hubspot_deals.sql
│   │   ├── stg_hubspot_contacts.sql
│   │   └── stg_product_usage.sql   # 7d + 30d rolling window metrics
│   └── marts/
│       ├── schema.yml           # Column-level data tests
│       ├── customer_health_score.sql  # ★ PERCENT_RANK composite score
│       ├── revenue_waterfall.sql      # LAG + CASE ARR movements
│       └── cohort_retention.sql       # DATEDIFF retention heatmap
│
├── tests/
│   └── assert_no_orphan_customers.sql  # Custom referential integrity test
│
├── macros/
│   └── generate_schema_name.sql
│
├── orchestration/
│   └── dags/
│       └── pulse_pipeline.py    # Airflow DAG — daily at 06:00 UTC
│
├── reverse_etl/
│   └── hubspot_writer.py        # Batch PATCH health scores → HubSpot CRM
│
├── monitoring/
│   └── pipeline_monitor.py      # Freshness + volume + failure → Slack alerts
│
├── dashboards/
│   └── queries/
│       ├── health_distribution.sql
│       ├── revenue_by_cohort.sql
│       ├── retention_heatmap.sql
│       └── product_usage_insights.sql
│
├── init_db/
│   └── 01_create_schemas.sql    # Auto-runs on Postgres init
│
└── docs/
    ├── architecture.md
    └── data_dictionary.md
```

---

## Key SQL Highlights

### Customer Health Score (`models/marts/customer_health_score.sql`)

```sql
-- Composite score built from four weighted pillars
ROUND(
    GREATEST(0, LEAST(100,
        (PERCENT_RANK() OVER (ORDER BY recent_dau)        * 40) +  -- Usage intensity
        (PERCENT_RANK() OVER (ORDER BY avg_features_30d)  * 25) +  -- Feature adoption
        (CASE WHEN current > previous THEN 20 ... END)           +  -- Trend momentum
        ((1 - PERCENT_RANK() OVER (ORDER BY tickets_30d)) * 15)     -- Support burden ↓
    ))
, 0) AS health_score
```

### Revenue Waterfall (`models/marts/revenue_waterfall.sql`)

```sql
CASE
    WHEN LAG(arr) OVER (PARTITION BY customer_id ORDER BY snapshot_month) IS NULL THEN 'New'
    WHEN arr > prev_arr  THEN 'Expansion'
    WHEN arr = 0         THEN 'Churned'
    WHEN arr < prev_arr  THEN 'Contraction'
    ELSE                      'Retained'
END AS revenue_movement
```

### Cohort Retention (`models/marts/cohort_retention.sql`)

```sql
DATEDIFF('month', cohort_month, activity_month) AS months_since_start,
ROUND(active_customers * 100.0 / cohort_size, 1) AS retention_rate_pct
```

---

## Dashboard Pages

| Page | Audience | Key Visuals |
|------|----------|-------------|
| Customer Health Overview | Customer Success | Risk tier donut, health score histogram, at-risk customer list |
| Revenue Waterfall | Finance / Leadership | Monthly ARR waterfall by movement type, cumulative ARR trend |
| Cohort Retention | Product | Retention heatmap (cohort × month), MoM retention delta |
| Product Usage Insights | Product | Feature adoption bar, DAU trend, engagement scatter |

---

## Data Quality

All dbt mart models include column-level tests:
- `unique` + `not_null` on primary keys
- `accepted_range` (0–100) on `health_score`
- `accepted_values` on `risk_tier` and `revenue_movement`
- Custom SQL test for referential integrity between usage and CRM data
- Source freshness checks (warn at 12h, error at 24h stale)

---

## Reverse ETL — Why It Matters

Most data projects stop at the dashboard. Pulse writes enriched signals
**back to HubSpot**, so CS reps see `health_score`, `risk_tier`, and
`usage_trend_pct` directly on the company record — no BI tool required.

---

## Makefile Commands

| Command | Description |
|---------|-------------|
| `make demo` | Full end-to-end: up + seed + run + test |
| `make seed` | Generate synthetic data → DuckDB |
| `make run` | Run all dbt models |
| `make test` | Run dbt data quality tests |
| `make reverse-etl` | Push health scores to HubSpot |
| `make clean` | Tear down containers + delete local DB |
