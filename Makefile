.PHONY: up down seed run test reverse-etl demo clean logs

# ── One command to run the entire Pulse stack ────────────────────────────────
demo: up seed run test
	@echo ""
	@echo "✅  Pulse is running!"
	@echo "    Airflow UI  → http://localhost:8080  (admin / admin)"
	@echo "    DuckDB file → pulse.duckdb"
	@echo ""

# ── Infrastructure ───────────────────────────────────────────────────────────
up:
	@echo "🐳  Starting Docker services..."
	docker-compose up -d
	@echo "⏳  Waiting for services to be healthy..."
	sleep 15

down:
	docker-compose down

logs:
	docker-compose logs -f

# ── Data pipeline ────────────────────────────────────────────────────────────
seed:
	@echo "🌱  Generating synthetic data & loading to DuckDB..."
	docker-compose exec dbt python -c "from ingestion.loader import DataLoader; l=DataLoader(); l.seed_all(); l.close()"

run:
	@echo "🔄  Running dbt models..."
	docker-compose exec dbt dbt deps --profiles-dir /usr/app/pulse
	docker-compose exec dbt dbt run  --profiles-dir /usr/app/pulse

test:
	@echo "🧪  Running dbt data quality tests..."
	docker-compose exec dbt dbt test --profiles-dir /usr/app/pulse --select tag:customer_health

reverse-etl:
	@echo "🔁  Pushing health scores back to HubSpot..."
	docker-compose exec dbt python -c "
from reverse_etl.hubspot_writer import HubSpotWriter
import os
w = HubSpotWriter(api_key=os.environ.get('HUBSPOT_ACCESS_TOKEN',''))
w.push_health_scores()
"

# ── Cleanup ───────────────────────────────────────────────────────────────────
clean:
	docker-compose down -v --remove-orphans
	rm -rf target/ logs/ dbt_packages/ pulse.duckdb
