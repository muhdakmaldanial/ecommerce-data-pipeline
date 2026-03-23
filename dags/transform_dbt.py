"""
DAG: transform_dbt
Purpose: Run dbt models to transform raw data into analytics-ready tables.
Schedule: Daily at 07:00 UTC (after extract_load completes)
Design: Runs staging → intermediate → marts in sequence with tests between each.
"""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.sensors.external_task import ExternalTaskSensor

DBT_DIR = "/opt/airflow/dbt_project"
DBT_CMD = f"cd {DBT_DIR} && dbt"
PROFILES = "--profiles-dir ."

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=3),
}


with DAG(
    dag_id="transform_dbt",
    default_args=default_args,
    description="Run dbt transformations: staging → intermediate → marts",
    schedule_interval="0 7 * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["silver", "gold", "dbt", "transform"],
) as dag:

    # Wait for extract_load to finish
    wait_for_extract = ExternalTaskSensor(
        task_id="wait_for_extract",
        external_dag_id="extract_load",
        external_task_id="log_summary",
        timeout=3600,
        poke_interval=30,
        mode="reschedule",
    )

    # Stage 1: Staging models (Bronze → Silver)
    run_staging = BashOperator(
        task_id="run_staging",
        bash_command=f"{DBT_CMD} run --select staging {PROFILES}",
    )

    test_staging = BashOperator(
        task_id="test_staging",
        bash_command=f"{DBT_CMD} test --select staging {PROFILES}",
    )

    # Stage 2: Intermediate models (Silver enrichment)
    run_intermediate = BashOperator(
        task_id="run_intermediate",
        bash_command=f"{DBT_CMD} run --select intermediate {PROFILES}",
    )

    test_intermediate = BashOperator(
        task_id="test_intermediate",
        bash_command=f"{DBT_CMD} test --select intermediate {PROFILES}",
    )

    # Stage 3: Mart models (Silver → Gold)
    run_marts = BashOperator(
        task_id="run_marts",
        bash_command=f"{DBT_CMD} run --select marts {PROFILES}",
    )

    test_marts = BashOperator(
        task_id="test_marts",
        bash_command=f"{DBT_CMD} test --select marts {PROFILES}",
    )

    # Generate docs after successful run
    generate_docs = BashOperator(
        task_id="generate_docs",
        bash_command=f"{DBT_CMD} docs generate {PROFILES}",
    )

    # DAG dependency chain
    (
        wait_for_extract
        >> run_staging
        >> test_staging
        >> run_intermediate
        >> test_intermediate
        >> run_marts
        >> test_marts
        >> generate_docs
    )
