"""
Airflow DAG that orchestrates the EV fleet analytics pipeline daily.

ingest -> spark pipeline -> fault detection -> energy analytics -> dashboard
"""
from datetime import datetime, timedelta

try:
    from airflow import DAG
    from airflow.operators.bash import BashOperator

    default_args = {
        "owner": "andrea",
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    }

    with DAG(
        dag_id="ev_fleet_analytics",
        default_args=default_args,
        schedule_interval="0 6 * * *",   # daily at 06:00
        start_date=datetime(2026, 1, 1),
        catchup=False,
        tags=["ev", "fleet", "analytics"],
    ) as dag:
        ingest = BashOperator(task_id="ingest",
                              bash_command="python src/generate_telemetry.py --vehicles 200 --days 1")
        pipeline = BashOperator(task_id="spark_pipeline", bash_command="python src/spark_pipeline.py")
        faults = BashOperator(task_id="fault_detection", bash_command="python src/fault_detection.py")
        energy = BashOperator(task_id="energy_analytics", bash_command="python src/energy_analytics.py")
        dash = BashOperator(task_id="build_dashboard", bash_command="python dashboards/build_dashboard.py")

        ingest >> pipeline >> [faults, energy] >> dash
except ImportError:
    # Airflow not installed — DAG file is still valid Python for inspection.
    dag = None
