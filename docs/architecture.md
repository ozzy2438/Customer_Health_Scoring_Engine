# Pulse — Architecture

## Overview

```
┌─────────────┐     ┌──────────────┐     ┌──────────────┐     ┌─────────────────┐
│  HubSpot    │────▶│  Python      │────▶│  DuckDB /    │────▶│  dbt Models     │
│  CRM API    │     │  Ingestion   │     │  Postgres    │     │  Staging →      │
│             │     │  Scripts     │     │  (raw layer) │     │  Marts          │
└─────────────┘     └──────────────┘     └──────────────┘     └────────┬────────┘
                                                                        │
┌─────────────┐     ┌──────────────┐     ┌──────────────┐              │
│  HubSpot    │◀────│  Reverse ETL │◀────│  Analytics   │◀─────────────┘
│  (enriched  │     │  Writer      │     │  Layer       │
│   fields)   │     │              │     │  (marts)     │
└─────────────┘     └──────────────┘     └──────┬───────┘
                                                 │
                                          ┌──────▼───────┐
                                          │  BI Dashboard │
                                          │  (4 pages)    │
                                          └──────────────┘
```

## Data Flow

| Step | Component | What Happens |
|------|-----------|--------------|
| 1 | `ingestion/hubspot_extractor.py` | REST API pagination → raw DataFrames |
| 2 | `ingestion/product_usage_generator.py` | Synthetic SaaS telemetry (dev) |
| 3 | `ingestion/loader.py` | Load raw DataFrames into DuckDB `raw` schema |
| 4 | dbt `models/staging/` | Rename, cast, normalise raw tables → `staging` views |
| 5 | dbt `models/marts/customer_health_score.sql` | Window functions → composite score |
| 6 | dbt `models/marts/revenue_waterfall.sql` | LAG + CASE → ARR movement categories |
| 7 | dbt `models/marts/cohort_retention.sql` | DATEDIFF → retention heatmap matrix |
| 8 | `reverse_etl/hubspot_writer.py` | Batch PATCH → HubSpot company properties |
| 9 | `monitoring/pipeline_monitor.py` | Freshness + volume + failure checks → Slack |

## dbt Model Layers

```
raw (source)
 └── staging (views)
      ├── stg_hubspot_companies
      ├── stg_hubspot_deals
      ├── stg_hubspot_contacts
      └── stg_product_usage       ← rolling window metrics
           └── marts (tables)
                ├── customer_health_score   ← PERCENT_RANK, composite score
                ├── revenue_waterfall       ← LAG, CASE movement
                └── cohort_retention        ← DATEDIFF, retention %
```

## Health Score Formula

```
Health Score (0–100) =
    PERCENT_RANK(recent_dau)        × 40   # usage intensity
  + PERCENT_RANK(avg_features_30d)  × 25   # feature adoption
  + trend_momentum_score            × 20   # 20 if growing, 10 if stable, 0 if declining
  + (1 – PERCENT_RANK(tickets_30d)) × 15   # inverse support burden
```

Risk Tiers: **Healthy** (≥75) | **Monitor** (50–74) | **At Risk** (25–49) | **Critical** (<25)

## Airflow DAG

```
[extract_hubspot]  ─┐
                    ├─▶ [run_dbt] ─▶ [test_dbt] ─▶ [reverse_etl] ─▶ [health_check]
[extract_usage]    ─┘
```

Schedule: Daily at 06:00 UTC. Retries: 2 × 5-minute backoff.
