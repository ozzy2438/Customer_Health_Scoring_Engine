-- Initialise Pulse database schemas (runs automatically on first Postgres start)

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;
CREATE SCHEMA IF NOT EXISTS pulse_meta;

-- Pipeline run audit table
CREATE TABLE IF NOT EXISTS pulse_meta.pipeline_runs (
    id               SERIAL PRIMARY KEY,
    pipeline_name    VARCHAR(128),
    run_id           VARCHAR(256),
    started_at       TIMESTAMP,
    completed_at     TIMESTAMP,
    records_processed INTEGER,
    records_failed   INTEGER,
    status           VARCHAR(32),
    created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
