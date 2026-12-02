import os
import sys
from datetime import datetime, timedelta

from airflow import DAG

# Сумісність з Airflow 2.x та 3.x (різні шляхи імпорту операторів)
try:
    from airflow.providers.standard.operators.bash import BashOperator
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:
    from airflow.operators.bash import BashOperator
    from airflow.operators.python import PythonOperator

# Додаємо шлях до наших скриптів, щоб Python їх бачив
SCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "scripts"))
sys.path.insert(0, SCRIPTS_DIR)


def extract_and_load():
    """Task 1: ЛР №1 — генерація та завантаження сирих даних у схему raw."""
    from data_generator import run_ingestion

    run_ingestion()


# Базові налаштування для DAG-а
default_args = {
    "owner": "data_engineer",
    "depends_on_past": False,
    "start_date": datetime(2026, 1, 1),
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,  # Кількість спроб перезапуску в разі помилки
    "retry_delay": timedelta(minutes=5),
}

# Шлях до dbt-проєкту обчислюється відносно цього файлу: <repo>/taxi_dbt
DBT_PROJECT_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "taxi_dbt")
)
DBT_PROFILES_DIR = DBT_PROJECT_DIR

with DAG(
    "taxi_elt_pipeline",
    default_args=default_args,
    description="Конвеєр завантаження та трансформації даних таксі-сервісу",
    schedule="@daily",  # Запуск кожного дня опівночі
    catchup=False,  # Не запускати за минулі дати при першому старті
) as dag:

    # Task 1: Видобуток та завантаження "сирих" даних (ЛР №1)
    extract_load_task = PythonOperator(
        task_id="extract_and_load_raw_data",
        python_callable=extract_and_load,
    )

    # Task 2: Трансформація даних за допомогою dbt (ЛР №2)
    dbt_run_task = BashOperator(
        task_id="dbt_run_transformations",
        bash_command=f"dbt run --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROFILES_DIR}",
    )

    # Task 3: Перевірка якості даних (Data Quality Gate)
    dbt_test_task = BashOperator(
        task_id="dbt_test_task",
        bash_command=f"dbt test --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROFILES_DIR}",
    )

    # Тести запускаються ПІСЛЯ трансформації, а та — ПІСЛЯ успішного завантаження
    extract_load_task >> dbt_run_task >> dbt_test_task
