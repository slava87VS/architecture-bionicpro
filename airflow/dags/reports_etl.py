from datetime import datetime, timedelta
from airflow import DAG
from airflow.providers.postgres.operators.postgres import PostgresOperator
from airflow.providers.http.operators.http import SimpleHttpOperator

default_args = {
    'owner': 'bionicpro',
    'depends_on_past': False,
    'start_date': datetime(2023, 1, 1),
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'bionicpro_reports_etl',
    default_args=default_args,
    description='ETL для витрины отчетов BionicPRO',
    schedule_interval='@daily', # Запуск каждый день
    catchup=False,
) as dag:

    create_olap_table = SimpleHttpOperator(
        task_id='create_olap_table',
        http_conn_id='clickhouse_http',
        endpoint='/?query=CREATE TABLE IF NOT EXISTS reports_db.prothetic_reports (user_id String, date Date, total_minutes UInt32, average_response_ms Float32) ENGINE = MergeTree() ORDER BY (user_id, date)',
        method='POST',
        headers={"Content-Type": "text/plain"},
    )

    load_data = SimpleHttpOperator(
        task_id='load_data_to_olap',
        http_conn_id='clickhouse_http',
        endpoint='/?query=INSERT INTO reports_db.prothetic_reports (user_id, date, total_minutes, average_response_ms) FORMAT JSONEachRow',
        method='POST',
        data='{"user_id": "prothetic1", "date": "2023-10-01", "total_minutes": 120, "average_response_ms": 45.5}\n{"user_id": "prothetic2", "date": "2023-10-01", "total_minutes": 90, "average_response_ms": 50.1}',
        headers={"Content-Type": "application/json"},
    )

    create_olap_table >> load_data