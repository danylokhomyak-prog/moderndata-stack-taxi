# Modern Data Stack: Таксі-сервіс (ЛР №1 — Data Lake / Ingestion)

Навчальний проєкт (варіант 19) з побудови аналітичного сховища за підходом **ELT**.
Перший етап — **Extract & Load**: генерація імітаційних транзакційних даних таксі-сервісу
і завантаження їх «як є» у «сирий» (Raw) шар DWH.

## Архітектура

```
Python (Faker + Pandas)  ──►  SQLAlchemy  ──►  PostgreSQL 15 (Docker)
   генерація OLTP-даних        to_sql()          схема raw
```

## Таблиці у схемі `raw`

| Таблиця          | Тип   | Опис                      | Навмисні проблеми якості даних |
|------------------|-------|---------------------------|--------------------------------|
| `passengers`     | вимір | Пасажири                  | ~10% `email = NULL`, ~5% дублікатів |
| `drivers`        | вимір | Водії                     | —                              |
| `vehicles`       | вимір | Автомобілі (FK -> drivers)| —                              |
| `rides`          | факт  | Поїздки                   | —                              |
| `driver_ratings` | факт  | Оцінки водіїв (1–5)       | 20% `comment = NULL`           |

Зв'язки: `vehicles.driver_id -> drivers`, `rides.{passenger_id, driver_id, vehicle_id}`,
`driver_ratings.{ride_id, driver_id, passenger_id}`.

Дані завантажуються без змін (принцип Raw-шару). Очищення — у ЛР №2 (dbt).

## Запуск

```bash
git clone https://github.com/<danylokhomyak-prog>/moderndata-stack-taxi.git
cd moderndata-stack-taxi

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

docker-compose up -d            # потрібен запущений Docker
python data_generator.py
```

## Перевірка

```bash
docker exec -it dwh_postgres psql -U admin -d taxi_dwh \
  -c "SELECT COUNT(*) FROM raw.driver_ratings;"
```

Скрипт ідемпотентний: повторний запуск перезаписує таблиці (`if_exists='replace'`).

## Підключення

`postgresql://admin:adminpassword@localhost:5432/taxi_dwh`

## Стек

Python 3.9+, Pandas, Faker, SQLAlchemy, PostgreSQL 15, Docker.

## ЛР №2: Analytics Engineering та dbt (схема «Зірка»)

Етап **Transform**: dbt перетворює «сирі» дані зі схеми `raw` на чисті таблиці у схемі `analytics`.

### Структура dbt-проєкту `taxi_dbt/`

```
taxi_dbt/
├── dbt_project.yml        # конфігурація проєкту
├── profiles.yml           # підключення до taxi_dwh
└── models/
    ├── staging/           # очищення (views)
    │   ├── src_taxi.yml   # опис джерел raw.*
    │   ├── stg_passengers.sql   # дедублікація, coalesce email
    │   ├── stg_drivers.sql
    │   ├── stg_vehicles.sql     # перевірка року випуску
    │   ├── stg_rides.sql        # fare >= 0
    │   └── stg_driver_ratings.sql
    └── marts/             # схема «Зірка» (tables)
        ├── dim_passengers.sql
        ├── dim_drivers.sql
        ├── dim_vehicles.sql
        ├── fct_rides.sql          # факт + fare_per_km
        ├── fct_driver_ratings.sql
        └── schema.yml             # dbt-тести
```

### Схема «Зірка»

Факти: `fct_rides`, `fct_driver_ratings`. Виміри: `dim_passengers`, `dim_drivers`, `dim_vehicles`.

### Запуск

```bash
pip install dbt-postgres
cd taxi_dbt
export DBT_PROFILES_DIR=.
dbt debug
dbt run
dbt test
```

## ЛР №3: Оркестрація в Apache Airflow та Data Quality Gates

DAG `taxi_elt_pipeline` (`airflow/dags/taxi_pipeline.py`) об'єднює ЛР №1 та ЛР №2 в єдиний автоматизований конвеєр:

1. `extract_and_load_raw_data` (PythonOperator) — генерація та завантаження сирих даних у схему `raw`;
2. `dbt_run_transformations` (BashOperator) — `dbt run`, побудова staging-views і схеми «Зірка»;
3. `dbt_test_task` (BashOperator) — `dbt test`, перевірка якості даних (Data Quality Gate).

Порядок виконання: `extract_load_task >> dbt_run_task >> dbt_test_task`. Розклад: `@daily`.

![Airflow Graph](airflow_graph.png)

### Запуск

```bash
pip install apache-airflow
export AIRFLOW_HOME=$(pwd)/airflow
airflow standalone   # UI: http://localhost:8080
```

## Результати проєкту

### Технології

- **Python** (Faker, Pandas, SQLAlchemy) — генерація та завантаження даних
- **Docker** — PostgreSQL 15 і Metabase в контейнерах
- **PostgreSQL** — сховище даних (шари raw та analytics)
- **dbt** — трансформації, схема «Зірка», тести та документація
- **Apache Airflow** — оркестрація конвеєра
- **Metabase** — BI-дашборди

### Архітектура

Python (Faker) → raw (PostgreSQL) → dbt (staging → marts) → Metabase. Весь конвеєр оркеструється Airflow DAG-ом.

### BI: Metabase

Динаміка поїздок за місяцями:

![Динаміка поїздок](images/metabase_rides_dynamics.png)

Топ-5 пасажирів за кількістю поїздок (join fct_rides та dim_passengers):

![Топ-5 пасажирів](images/metabase_top5_passengers.png)

### Data Lineage (dbt docs)

Шлях даних від сирих таблиць raw_taxi через staging до вітрин dim_* та fct_*:

![Data Lineage](images/dbt_lineage.png)

### Запуск Metabase та документації

~~~bash
docker-compose up -d            # Metabase: http://localhost:3000
cd taxi_dbt
export DBT_PROFILES_DIR=.
dbt docs generate
dbt docs serve --port 8081      # http://localhost:8081
~~~
