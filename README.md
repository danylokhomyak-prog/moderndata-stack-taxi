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
