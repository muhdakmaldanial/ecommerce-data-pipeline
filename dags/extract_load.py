"""
DAG: extract_load
Purpose: Load raw CSV source files into the Bronze (raw) schema.
Schedule: Daily at 06:00 UTC
Design: Idempotent — truncates target partition before insert.
"""

from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook

DATA_DIR = Path("/opt/airflow/data/generated")

SOURCES = {
    "orders": {
        "file": "orders.csv",
        "table": "raw.orders",
    },
    "customers": {
        "file": "customers.csv",
        "table": "raw.customers",
    },
    "products": {
        "file": "products.csv",
        "table": "raw.products",
    },
    "payments": {
        "file": "payments.csv",
        "table": "raw.payments",
    },
}

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


def extract_and_load(source_name: str, **context):
    """
    Extract a CSV file and load it into the raw schema.

    Adds metadata columns:
        _loaded_at:    Timestamp of ingestion
        _source_file:  Original filename
        _run_date:     Logical execution date from Airflow
    """
    config = SOURCES[source_name]
    file_path = DATA_DIR / config["file"]
    run_date = context["ds"]

    if not file_path.exists():
        raise FileNotFoundError(f"Source file not found: {file_path}")

    df = pd.read_csv(file_path)

    # Add metadata columns for lineage tracking
    df["_loaded_at"] = datetime.utcnow().isoformat()
    df["_source_file"] = config["file"]
    df["_run_date"] = run_date

    hook = PostgresHook(postgres_conn_id="warehouse")
    engine = hook.get_sqlalchemy_engine()

    # Idempotent load: delete existing data for this run date, then insert
    with engine.begin() as conn:
        schema, table = config["table"].split(".")
        conn.execute(
            f"DELETE FROM {config['table']} WHERE _run_date = %s",
            (run_date,),
        )
        df.to_sql(
            name=table,
            con=conn,
            schema=schema,
            if_exists="append",
            index=False,
        )

    row_count = len(df)
    context["ti"].xcom_push(key=f"{source_name}_row_count", value=row_count)

    print(f"[{source_name}] Loaded {row_count} rows into {config['table']}")
    return row_count


def log_summary(**context):
    """Log extraction summary with row counts from all sources."""
    ti = context["ti"]
    total = 0
    for source_name in SOURCES:
        count = ti.xcom_pull(key=f"{source_name}_row_count") or 0
        print(f"  {source_name}: {count} rows")
        total += count
    print(f"  TOTAL: {total} rows loaded into raw schema")


with DAG(
    dag_id="extract_load",
    default_args=default_args,
    description="Load CSV sources into the raw (Bronze) schema",
    schedule_interval="0 6 * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["bronze", "extract", "raw"],
) as dag:

    extract_tasks = []
    for source_name in SOURCES:
        task = PythonOperator(
            task_id=f"extract_{source_name}",
            python_callable=extract_and_load,
            op_kwargs={"source_name": source_name},
        )
        extract_tasks.append(task)

    summary_task = PythonOperator(
        task_id="log_summary",
        python_callable=log_summary,
    )

    extract_tasks >> summary_task
