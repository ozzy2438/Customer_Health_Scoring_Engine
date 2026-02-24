from pydantic_settings import BaseSettings
from pydantic import Field, SecretStr
from typing import Literal


class HubSpotConfig(BaseSettings):
    access_token: SecretStr = Field(..., env="HUBSPOT_ACCESS_TOKEN")
    rate_limit_calls: int = Field(default=100, env="HUBSPOT_RATE_LIMIT_CALLS")
    rate_limit_window: int = Field(default=10, env="HUBSPOT_RATE_LIMIT_WINDOW")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


class DatabaseConfig(BaseSettings):
    host: str = Field(default="localhost", env="DB_HOST")
    port: int = Field(default=5432, env="DB_PORT")
    name: str = Field(default="pulse_db", env="DB_NAME")
    user: str = Field(default="pulse", env="DB_USER")
    password: SecretStr = Field(default="pulse_local", env="DB_PASSWORD")
    schema_raw: str = Field(default="raw", env="DB_SCHEMA_RAW")
    schema_analytics: str = Field(default="analytics", env="DB_SCHEMA_ANALYTICS")
    # DuckDB path for local dev
    duckdb_path: str = Field(default="pulse.duckdb", env="DBT_DB_PATH")

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


class PipelineConfig(BaseSettings):
    environment: Literal["dev", "staging", "prod"] = Field(
        default="dev", env="PULSE_ENV"
    )

    # Health Score tuning — adjustable without code changes
    weight_usage_intensity: float = Field(default=0.40)
    weight_feature_adoption: float = Field(default=0.25)
    weight_trend_momentum: float = Field(default=0.20)
    weight_support_burden: float = Field(default=0.15)

    # Alerting
    slack_webhook_url: str = Field(default="", env="SLACK_WEBHOOK_URL")
    alert_staleness_hours: int = Field(default=24)
    alert_min_records: int = Field(default=50)
    alert_max_failure_pct: float = Field(default=5.0)

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


class Settings:
    def __init__(self):
        self.hubspot = HubSpotConfig()
        self.database = DatabaseConfig()
        self.pipeline = PipelineConfig()


settings = Settings()
