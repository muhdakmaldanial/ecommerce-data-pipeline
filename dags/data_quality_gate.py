"""
DAG: data_quality_gate
Purpose: Run Great Expectations validation checkpoints between pipeline layers.
Schedule: Triggered after extract_load completes.
Design: Blocks downstream dbt transforms if critical expectations fail.
"""

from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.empty import EmptyOperator
from airflow.sensors.external_task import ExternalTaskSensor


default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}


def run_expectations(**context):
    """
    Run Great Expectations checkpoint against the raw layer.

    Returns a dict with validation results for downstream branching.
    """
    # In production, this would run:
    #   checkpoint = ge_context.get_checkpoint("raw_checkpoint")
    #   result = checkpoint.run()
    # For portfolio demonstration, we simulate the validation logic.

    import pandas as pd
    from pathlib import Path

    data_dir = Path("/opt/airflow/data/generated")
    results = {}

    for source_file in ["orders.csv", "customers.csv", "products.csv", "payments.csv"]:
        filepath = data_dir / source_file
        if not filepath.exists():
            results[source_file] = {
                "success": False,
                "reason": "File not found",
            }
            continue

        df = pd.read_csv(filepath)
        checks = {
            "row_count_gt_zero": len(df) > 0,
            "no_fully_null_rows": df.dropna(how="all").shape[0] == len(df),
            "has_expected_columns": len(df.columns) >= 3,
        }

        results[source_file] = {
            "success": all(checks.values()),
            "checks": checks,
            "row_count": len(df),
        }

    context["ti"].xcom_push(key="validation_results", value=results)

    all_passed = all(r["success"] for r in results.values())
    print(f"Validation {'PASSED' if all_passed else 'FAILED'}: {results}")
    return results


def decide_branch(**context):
    """Branch based on validation results: proceed or block."""
    results = context["ti"].xcom_pull(
        task_ids="run_expectations", key="validation_results",
    )
    all_passed = all(r["success"] for r in results.values())
    return "quality_passed" if all_passed else "quality_failed"


def notify_failure(**context):
    """Log validation failure (would send Slack/email alert in production)."""
    results = context["ti"].xcom_pull(
        task_ids="run_expectations", key="validation_results",
    )
    failed = {k: v for k, v in results.items() if not v["success"]}
    print(f"DATA QUALITY GATE FAILED. Blocking downstream transforms.")
    print(f"Failed sources: {list(failed.keys())}")
    for source, detail in failed.items():
        print(f"  {source}: {detail}")
    raise Exception("Data quality gate failed — downstream transforms blocked.")


with DAG(
    dag_id="data_quality_gate",
    default_args=default_args,
    description="Validate raw data quality before dbt transforms",
    schedule_interval="0 6 * * *",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    tags=["quality", "validation", "gate"],
) as dag:

    wait_for_extract = ExternalTaskSensor(
        task_id="wait_for_extract",
        external_dag_id="extract_load",
        external_task_id="log_summary",
        timeout=3600,
        poke_interval=30,
        mode="reschedule",
    )

    validate = PythonOperator(
        task_id="run_expectations",
        python_callable=run_expectations,
    )

    branch = BranchPythonOperator(
        task_id="decide_branch",
        python_callable=decide_branch,
    )

    passed = EmptyOperator(task_id="quality_passed")

    failed = PythonOperator(
        task_id="quality_failed",
        python_callable=notify_failure,
    )

    wait_for_extract >> validate >> branch
    branch >> [passed, failed]
