.PHONY: up down generate dbt-run dbt-test dbt-docs test lint ci clean

up:
	docker compose up -d
	@echo "Airflow UI: http://localhost:8080 (admin/admin)"

down:
	docker compose down

generate:
	python scripts/generate_ecommerce_data.py

dbt-run:
	cd dbt_project && dbt run --profiles-dir .

dbt-test:
	cd dbt_project && dbt test --profiles-dir .

dbt-docs:
	cd dbt_project && dbt docs generate --profiles-dir . && dbt docs serve --profiles-dir .

test:
	python -m pytest tests/ -v

lint:
	cd dbt_project && sqlfluff lint models/ --dialect postgres
	ruff check dags/ scripts/ tests/

ci: lint test dbt-run dbt-test
	@echo "CI pipeline passed."

clean:
	docker compose down -v
	rm -rf data/generated/*.csv logs/*.log
