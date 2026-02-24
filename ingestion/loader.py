import duckdb
import pandas as pd
import logging
from pathlib import Path

logger = logging.getLogger("pulse.loader")


class DataLoader:
    """Load raw DataFrames into DuckDB (dev) or PostgreSQL (prod)."""

    SCHEMAS = ["raw", "staging", "analytics", "pulse_meta"]

    def __init__(self, db_path: str = "pulse.duckdb"):
        self.db_path = db_path
        self.conn = duckdb.connect(db_path)
        self._ensure_schemas()

    def _ensure_schemas(self):
        for schema in self.SCHEMAS:
            self.conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
        # Pipeline run audit table
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS pulse_meta.pipeline_runs (
                pipeline_name   VARCHAR,
                run_id          VARCHAR,
                started_at      TIMESTAMP,
                completed_at    TIMESTAMP,
                records_processed INTEGER,
                records_failed  INTEGER,
                status          VARCHAR
            )
        """)

    def load_dataframe(
        self,
        df: pd.DataFrame,
        table_name: str,
        schema: str = "raw",
    ):
        """Load a DataFrame into a table, replacing any existing data."""
        df = df.copy()
        df["_loaded_at"] = pd.Timestamp.utcnow()
        full_name = f"{schema}.{table_name}"
        self.conn.execute(
            f"CREATE OR REPLACE TABLE {full_name} AS SELECT * FROM df"
        )
        logger.info(f"Loaded {len(df)} rows into {full_name}")

    def seed_all(self):
        """Generate and load all synthetic data (dev entrypoint)."""
        from ingestion.product_usage_generator import (
            generate_product_usage,
            generate_fake_hubspot_companies,
            generate_fake_hubspot_deals,
            generate_fake_hubspot_contacts,
        )

        logger.info("Seeding synthetic product usage data...")
        self.load_dataframe(generate_product_usage(), "product_usage")

        logger.info("Seeding fake HubSpot company data...")
        self.load_dataframe(generate_fake_hubspot_companies(), "hubspot_companies")

        logger.info("Seeding fake HubSpot deal data...")
        self.load_dataframe(generate_fake_hubspot_deals(), "hubspot_deals")

        logger.info("Seeding fake HubSpot contact data...")
        self.load_dataframe(generate_fake_hubspot_contacts(), "hubspot_contacts")

        logger.info("All seed data loaded successfully.")

    def close(self):
        self.conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    loader = DataLoader()
    loader.seed_all()
    loader.close()
