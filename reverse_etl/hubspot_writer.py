"""
Reverse ETL — HubSpot Writer
────────────────────────────
Pushes enriched customer health scores back to HubSpot company records,
making the data available directly inside the CRM for Customer Success reps.
"""

import duckdb
import logging
import requests
from ingestion.hubspot_client import HubSpotClient

logger = logging.getLogger("pulse.reverse_etl")

# HubSpot custom property definitions
CUSTOM_PROPERTIES = [
    {
        "name": "health_score",
        "label": "Customer Health Score",
        "type": "number",
        "fieldType": "number",
        "groupName": "companyinformation",
    },
    {
        "name": "risk_tier",
        "label": "Risk Tier",
        "type": "enumeration",
        "fieldType": "select",
        "groupName": "companyinformation",
        "options": [
            {"label": t, "value": t, "displayOrder": i}
            for i, t in enumerate(["Healthy", "Monitor", "At Risk", "Critical"])
        ],
    },
    {
        "name": "usage_trend_pct",
        "label": "Usage Trend %",
        "type": "number",
        "fieldType": "number",
        "groupName": "companyinformation",
    },
    {
        "name": "pulse_last_updated",
        "label": "Pulse Last Updated",
        "type": "datetime",
        "fieldType": "date",
        "groupName": "companyinformation",
    },
]


class HubSpotWriter:
    """Reverse ETL: Push enriched health scores back to HubSpot CRM."""

    BASE_URL = "https://api.hubapi.com"

    def __init__(self, api_key: str, db_path: str = "pulse.duckdb"):
        self.client = HubSpotClient(access_token=api_key)
        self.db_path = db_path

    def ensure_custom_properties(self):
        """Create Pulse custom properties on HubSpot companies if missing."""
        existing_url = f"{self.BASE_URL}/crm/v3/properties/companies"
        response = self.client.session.get(existing_url)
        existing = {p["name"] for p in response.json().get("results", [])}

        for prop in CUSTOM_PROPERTIES:
            if prop["name"] not in existing:
                resp = self.client.session.post(existing_url, json=prop)
                if resp.status_code in (200, 201):
                    logger.info(f"Created HubSpot property: {prop['name']}")
                else:
                    logger.warning(
                        f"Could not create property {prop['name']}: {resp.text[:200]}"
                    )

    def _load_enriched_data(self):
        """Read health scores from the analytics layer."""
        conn = duckdb.connect(self.db_path, read_only=True)
        df = conn.execute("""
            SELECT
                customer_id     AS hubspot_company_id,
                health_score,
                risk_tier,
                usage_trend_pct,
                snapshot_date
            FROM analytics.customer_health_score
            WHERE customer_id IS NOT NULL
        """).df()
        conn.close()
        logger.info(f"Loaded {len(df)} health score records for reverse ETL")
        return df

    def push_health_scores(self):
        """Batch update HubSpot companies with enriched Pulse scores."""
        self.ensure_custom_properties()
        df = self._load_enriched_data()

        from datetime import datetime, timezone
        now_iso = datetime.now(timezone.utc).isoformat()

        updates = [
            {
                "id": str(row["hubspot_company_id"]),
                "properties": {
                    "health_score": str(row["health_score"]),
                    "risk_tier": row["risk_tier"],
                    "usage_trend_pct": str(row["usage_trend_pct"]),
                    "pulse_last_updated": now_iso,
                },
            }
            for _, row in df.iterrows()
        ]

        result = self.client.batch_update("companies", updates)
        logger.info(
            f"Reverse ETL complete — updated {result['total_updated']} "
            f"companies in HubSpot"
        )
        return result
