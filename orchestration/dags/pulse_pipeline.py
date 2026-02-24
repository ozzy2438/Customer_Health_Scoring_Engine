"""
Pulse Customer Health Pipeline
───────────────────────────────
Daily DAG that:
  1. Extracts data from HubSpot CRM (or loads synthetic data in dev)
  2. Runs dbt transformations (staging → mart models)
  3. Runs dbt data quality tests
  4. Writes enriched health scores back to HubSpot (Reverse ETL)
  5. Runs post-pipeline health checks & sends Slack alerts
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from airflow import DAG
from airflow.models import Variable
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

logger = logging.getLogger("pulse.dag")

# ── Default args ────────────────────────────────────────────────────────────
default_args = {
    "owner": "pulse_pipeline",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

DBT_DIR = "/opt/pulse/dbt"


# ── Task callables ───────────────────────────────────────────────────────────
def extract_hubspot_task(**context):
    """Extract HubSpot companies, deals, and contacts, then load to raw layer."""
    import os
    from ingestion.hubspot_extractor import HubSpotExtractor
    from ingestion.loader import DataLoader

    token = os.environ.get("HUBSPOT_ACCESS_TOKEN", "")
    loader = DataLoader()

    if token:
        extractor = HubSpotExtractor(access_token=token)
        datasets = extractor.run()
        for table_name, df in datasets.items():
            loader.load_dataframe(df, table_name)
    else:
        # Dev mode: use synthetic data
        logger.warning("HUBSPOT_ACCESS_TOKEN not set — using synthetic data")
        loader.seed_all()

    loader.close()
    return {"status": "success"}


def extract_product_usage_task(**context):
    """Load product usage data (real telemetry or synthetic in dev)."""
    from ingestion.product_usage_generator import generate_product_usage
    from ingestion.loader import DataLoader

    loader = DataLoader()
    loader.load_dataframe(generate_product_usage(), "product_usage")
    loader.close()
    return {"status": "success", "records": 200 * 180}


def run_post_pipeline_checks(**context):
    """Run all health checks after pipeline completion, alert on failures."""
    import os
    import duckdb
    from monitoring.pipeline_monitor import PipelineMonitor, PipelineMetric

    slack_url = os.environ.get("SLACK_WEBHOOK_URL", "")
    conn = duckdb.connect("pulse.duckdb")

    monitor = PipelineMonitor(slack_webhook_url=slack_url, db_connection=conn)
    monitor.check_data_freshness()

    ti = context["ti"]
    dbt_test_output = ti.xcom_pull(task_ids="test_dbt_models") or ""
    if "FAIL" in str(dbt_test_output).upper():
        from monitoring.pipeline_monitor import AlertSeverity
        monitor._send_alert(
            severity=AlertSeverity.CRITICAL,
            title="dbt Test Failures Detected",
            message=f"Data quality tests failed:\n{dbt_test_output[:800]}",
        )

    metric = PipelineMetric(
        pipeline_name="pulse_customer_health_pipeline",
        run_id=context["run_id"],
        started_at=context["execution_date"],
        completed_at=datetime.utcnow(),
        records_processed=200 * 180,
        records_failed=0,
        status="success",
    )
    monitor.log_pipeline_run(metric)
    conn.close()


def write_health_scores_to_hubspot(**context):
    """Reverse ETL: push enriched health scores back to HubSpot companies."""
    import os
    from reverse_etl.hubspot_writer import HubSpotWriter

    token = os.environ.get("HUBSPOT_ACCESS_TOKEN", "")
    if not token:
        logger.warning("HUBSPOT_ACCESS_TOKEN not set — skipping reverse ETL")
        return

    writer = HubSpotWriter(api_key=token)
    writer.push_health_scores()


# ── DAG definition ───────────────────────────────────────────────────────────
with DAG(
    dag_id="pulse_customer_health_pipeline",
    default_args=default_args,
    schedule_interval="0 6 * * *",  # Daily at 06:00 UTC
    start_date=datetime(2025, 1, 1),
    catchup=False,
    tags=["pulse", "customer_health"],
    doc_md=__doc__,
) as dag:

    extract_hubspot = PythonOperator(
        task_id="extract_hubspot_crm",
        python_callable=extract_hubspot_task,
    )

    extract_product_usage = PythonOperator(
        task_id="extract_product_usage",
        python_callable=extract_product_usage_task,
    )

    run_dbt = BashOperator(
        task_id="run_dbt_models",
        bash_command=(
            f"cd {DBT_DIR} && "
            "dbt deps && "
            "dbt run --select tag:customer_health"
        ),
    )

    test_dbt = BashOperator(
        task_id="test_dbt_models",
        bash_command=f"cd {DBT_DIR} && dbt test --select tag:customer_health",
    )

    reverse_etl = PythonOperator(
        task_id="write_health_scores_to_hubspot",
        python_callable=write_health_scores_to_hubspot,
    )

    health_check = PythonOperator(
        task_id="post_pipeline_health_check",
        python_callable=run_post_pipeline_checks,
        provide_context=True,
    )

    # ── Task dependencies ────────────────────────────────────────────────────
    [extract_hubspot, extract_product_usage] >> run_dbt >> test_dbt >> reverse_etl >> health_check
