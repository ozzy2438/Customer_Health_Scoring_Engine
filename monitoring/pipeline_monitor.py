"""
Pipeline Health Monitor
────────────────────────
Three-layer monitoring:
  1. Data freshness  — alert if data > 24 h stale
  2. Volume anomaly  — alert if record count below threshold
  3. Failure rate    — alert if >5% records fail transformation

Alerts are sent to a Slack webhook channel.
"""

import logging
import requests
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

logger = logging.getLogger("pulse.monitor")


class AlertSeverity(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class PipelineMetric:
    pipeline_name: str
    run_id: str
    started_at: datetime
    completed_at: datetime | None
    records_processed: int
    records_failed: int
    status: str  # "success" | "partial_failure" | "failed"


class PipelineMonitor:
    """Monitors pipeline health and sends alerts via Slack webhook."""

    def __init__(self, slack_webhook_url: str, db_connection):
        self.slack_url = slack_webhook_url
        self.db = db_connection
        self.thresholds = {
            "max_run_duration_minutes": 30,
            "max_failure_rate_pct": 5,
            "min_expected_records": 50,
            "max_staleness_hours": 24,
        }

    def check_data_freshness(self) -> AlertSeverity | None:
        """Alert if product usage data hasn't refreshed within threshold."""
        try:
            result = self.db.execute("""
                SELECT MAX(_loaded_at) AS last_load
                FROM raw.product_usage
            """).fetchone()
        except Exception as exc:
            logger.error(f"Could not check freshness: {exc}")
            return None

        last_load = result[0]
        if last_load is None:
            self._send_alert(
                severity=AlertSeverity.CRITICAL,
                title="No Data Found",
                message="raw.product_usage table is empty or missing.",
            )
            return AlertSeverity.CRITICAL

        staleness_hours = (datetime.utcnow() - last_load).total_seconds() / 3600

        if staleness_hours > self.thresholds["max_staleness_hours"]:
            self._send_alert(
                severity=AlertSeverity.CRITICAL,
                title="Data Freshness Alert",
                message=(
                    f"Product usage data is {staleness_hours:.1f} hours stale.\n"
                    f"Last load: {last_load.isoformat()}\n"
                    f"Threshold: {self.thresholds['max_staleness_hours']}h"
                ),
            )
            return AlertSeverity.CRITICAL

        logger.info(f"Freshness OK — data is {staleness_hours:.1f}h old")
        return None

    def check_record_volume(self, metric: PipelineMetric) -> AlertSeverity | None:
        """Alert if record volume drops below expected minimum."""
        if metric.records_processed < self.thresholds["min_expected_records"]:
            self._send_alert(
                severity=AlertSeverity.WARNING,
                title="Low Record Volume",
                message=(
                    f"Pipeline '{metric.pipeline_name}' processed only "
                    f"{metric.records_processed} records "
                    f"(expected >= {self.thresholds['min_expected_records']})"
                ),
            )
            return AlertSeverity.WARNING
        return None

    def check_failure_rate(self, metric: PipelineMetric) -> AlertSeverity | None:
        """Alert if too many records failed transformation."""
        if metric.records_processed == 0:
            return None

        failure_rate = (metric.records_failed / metric.records_processed) * 100

        if failure_rate > self.thresholds["max_failure_rate_pct"]:
            self._send_alert(
                severity=AlertSeverity.CRITICAL,
                title="High Failure Rate",
                message=(
                    f"Pipeline '{metric.pipeline_name}' has a "
                    f"{failure_rate:.1f}% failure rate "
                    f"({metric.records_failed}/{metric.records_processed} records)"
                ),
            )
            return AlertSeverity.CRITICAL
        return None

    def log_pipeline_run(self, metric: PipelineMetric):
        """Persist run metadata to pulse_meta.pipeline_runs for auditing."""
        try:
            self.db.execute("""
                INSERT INTO pulse_meta.pipeline_runs
                    (pipeline_name, run_id, started_at, completed_at,
                     records_processed, records_failed, status)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                metric.pipeline_name,
                metric.run_id,
                metric.started_at,
                metric.completed_at,
                metric.records_processed,
                metric.records_failed,
                metric.status,
            ))
        except Exception as exc:
            logger.error(f"Could not log pipeline run: {exc}")

    def _send_alert(
        self, severity: AlertSeverity, title: str, message: str
    ):
        """Send a formatted alert to the configured Slack channel."""
        if not self.slack_url:
            logger.warning(f"[{severity.value.upper()}] {title} | {message}")
            return

        color_map = {
            AlertSeverity.INFO: "#36a64f",
            AlertSeverity.WARNING: "#ff9900",
            AlertSeverity.CRITICAL: "#ff0000",
        }

        payload = {
            "attachments": [
                {
                    "color": color_map[severity],
                    "title": f"Pulse Pipeline — {title}",
                    "text": message,
                    "footer": "Pulse Pipeline Monitor",
                    "ts": int(datetime.utcnow().timestamp()),
                }
            ]
        }

        try:
            resp = requests.post(self.slack_url, json=payload, timeout=10)
            resp.raise_for_status()
        except Exception as exc:
            logger.error(f"Could not send Slack alert: {exc}")

        logger.info(f"Alert sent: [{severity.value}] {title}")
