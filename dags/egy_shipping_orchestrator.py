from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

default_args = {
    'owner': 'data_engineer',
    'depends_on_past': False,
    'start_date': datetime(2026, 6, 20),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    dag_id='egy_shipping_dbt_pipeline',
    default_args=default_args,
    description='Daily pipeline to generate shipping data and update dbt warehouse',
    schedule_interval='0 1 * * *', 
    catchup=True, 
) as dag:

    # Task 1: Run Python script from the root project folder inside the container
    generate_data_task = BashOperator(
        task_id='generate_daily_data',
        bash_command='python /opt/airflow/dags_folder/data_generation.py --date {{ ds }}',
    )

    # Task 2: Run dbt models incrementally
    dbt_run_task = BashOperator(
        task_id='dbt_run',
        bash_command='~/.local/bin/dbt run --project-dir /opt/airflow/dags_folder --profiles-dir /opt/airflow/dags_folder',
    )

    generate_data_task >> dbt_run_task