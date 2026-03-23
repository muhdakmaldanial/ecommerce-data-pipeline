# E-Commerce Data Pipeline

**An end-to-end data pipeline that ingests raw e-commerce events, transforms them through a medallion architecture, and serves analytics-ready tables — orchestrated by Airflow, transformed by dbt, and validated by Great Expectations.**

[![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)](https://python.org)
[![Airflow](https://img.shields.io/badge/Airflow-2.8+-017CEE?logo=apacheairflow&logoColor=white)](https://airflow.apache.org)
[![dbt](https://img.shields.io/badge/dbt-1.7+-FF694B?logo=dbt&logoColor=white)](https://getdbt.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql&logoColor=white)](https://postgresql.org)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

---

## Architecture

```
┌─────────────────┐     ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Raw Sources   │────▶│   Airflow     │────▶│     dbt      │────▶│   Analytics  │
│  (CSV / API)    │     │  Orchestrator │     │  Transform   │     │    Marts     │
└─────────────────┘     └──────┬───────┘     └──────┬───────┘     └──────┬───────┘
                               │                     │                     │
                               ▼                     ▼                     ▼
                        ┌──────────────┐     ┌──────────────┐     ┌──────────────┐
                        │  PostgreSQL   │     │  Great       │     │  Metabase /  │
                        │  (Warehouse)  │     │  Expectations│     │  Power BI    │
                        └──────────────┘     │  (DQ Gates)  │     └──────────────┘
                                             └──────────────┘
```

### Data Flow (Medallion Architecture)

| Layer | Schema | Purpose | Owner |
|-------|--------|---------|-------|
| **Bronze** | `raw` | Exact copy of source data, append-only | Airflow extract DAG |
| **Silver** | `staging` + `intermediate` | Cleaned, typed, deduplicated, joined | dbt models |
| **Gold** | `marts` | Business-ready dimensional models | dbt models |

---

## What This Project Demonstrates

| Skill | How It's Shown |
|-------|---------------|
| **Orchestration** | Airflow DAGs with retries, SLAs, alerting, and idempotent task design |
| **Data Modeling** | Star schema with fact + dimension tables, slowly changing dimensions (SCD Type 2) |
| **Transformation** | dbt models with incremental loads, Jinja macros, and ref() lineage |
| **Data Quality** | Great Expectations suites that gate promotion from bronze → silver |
| **Testing** | dbt tests (unique, not_null, relationships, custom), pytest for extract logic |
| **Infrastructure** | Docker Compose with Airflow, PostgreSQL, and all dependencies |
| **CI/CD** | GitHub Actions running dbt tests + linting on every PR |
| **Documentation** | dbt docs, architecture diagrams, data dictionary |

---

## Quick Start

```bash
# Clone the repo
git clone https://github.com/muhdakmaldanial/ecommerce-data-pipeline.git
cd ecommerce-data-pipeline

# Start all services (Airflow + PostgreSQL)
docker compose up -d

# Generate synthetic e-commerce data
python scripts/generate_ecommerce_data.py

# Access Airflow UI
open http://localhost:8080  # admin / admin

# Run dbt transformations manually (optional)
cd dbt_project
dbt run --profiles-dir .
dbt test --profiles-dir .

# Generate dbt documentation
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

---

## Project Structure

```
ecommerce-data-pipeline/
├── dags/
│   ├── extract_load.py              # Bronze: CSV/API → raw schema
│   ├── transform_dbt.py             # Silver/Gold: trigger dbt run
│   └── data_quality_gate.py         # Validate before promotion
├── dbt_project/
│   ├── models/
│   │   ├── staging/                 # 1:1 cleaned source models
│   │   │   ├── stg_orders.sql
│   │   │   ├── stg_customers.sql
│   │   │   ├── stg_products.sql
│   │   │   └── stg_payments.sql
│   │   ├── intermediate/            # Joined, enriched models
│   │   │   ├── int_orders_enriched.sql
│   │   │   └── int_customer_lifetime.sql
│   │   └── marts/                   # Business-ready tables
│   │       ├── fct_orders.sql
│   │       ├── fct_revenue_daily.sql
│   │       ├── dim_customers.sql
│   │       └── dim_products.sql
│   ├── tests/                       # Custom dbt tests
│   ├── macros/                      # Reusable Jinja macros
│   ├── seeds/                       # Reference data (country codes, etc.)
│   ├── dbt_project.yml
│   └── profiles.yml
├── great_expectations/
│   ├── expectations/                # DQ suite definitions
│   └── checkpoints/                 # Validation checkpoints
├── docker/
│   ├── Dockerfile.airflow
│   └── init.sql                     # Database bootstrap
├── scripts/
│   └── generate_ecommerce_data.py   # Synthetic data generator
├── tests/
│   ├── test_extract.py
│   └── test_data_quality.py
├── docs/
│   ├── architecture.md
│   └── data_dictionary.md
├── .github/workflows/
│   └── ci.yml                       # dbt test + lint on PR
├── docker-compose.yml
├── requirements.txt
├── Makefile
└── README.md
```

---

## Airflow DAGs

### `extract_load` — Bronze Layer
- Reads CSV source files (orders, customers, products, payments)
- Loads into `raw` schema with metadata columns (`_loaded_at`, `_source_file`)
- Idempotent: uses `TRUNCATE + INSERT` per source per run date

### `transform_dbt` — Silver + Gold Layers
- Triggers `dbt run` targeting staging → intermediate → marts
- Incremental models only process new/changed records
- Runs `dbt test` after each model group

### `data_quality_gate` — Validation
- Runs Great Expectations checkpoints between layers
- Blocks downstream tasks if critical expectations fail
- Logs all validation results with run metadata

---

## Data Model (Gold Layer)

### Fact Tables
| Table | Grain | Key Metrics |
|-------|-------|-------------|
| `fct_orders` | One row per order | order_total, item_count, discount_amount |
| `fct_revenue_daily` | One row per day per product category | revenue, orders, avg_order_value |

### Dimension Tables
| Table | Type | Key Attributes |
|-------|------|---------------|
| `dim_customers` | SCD Type 2 | name, email, segment, lifetime_value, first_order_date |
| `dim_products` | SCD Type 1 | name, category, price, supplier |

---

## Makefile Commands

```bash
make up          # Start Docker services
make down        # Stop Docker services
make generate    # Generate synthetic data
make dbt-run     # Run dbt models
make dbt-test    # Run dbt tests
make dbt-docs    # Generate + serve dbt docs
make test        # Run pytest suite
make lint        # Run sqlfluff + ruff
make ci          # Full CI pipeline (lint + test + dbt)
```

---

## Tech Stack

| Component | Technology | Why |
|-----------|-----------|-----|
| Orchestration | Apache Airflow 2.8 | Industry standard, DAG-based scheduling |
| Transformation | dbt Core 1.7 | SQL-first, testable, documented transforms |
| Database | PostgreSQL 16 | Production-grade OLAP-capable warehouse |
| Data Quality | Great Expectations | Declarative expectations with rich reporting |
| Containerization | Docker Compose | One-command local development |
| CI/CD | GitHub Actions | Automated testing on every PR |
| Linting | sqlfluff + ruff | SQL and Python code quality |

---

## License

MIT License. See [LICENSE](LICENSE) for details.
