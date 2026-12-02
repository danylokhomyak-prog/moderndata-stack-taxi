import random

import pandas as pd
from faker import Faker
from sqlalchemy import create_engine, text

fake = Faker("uk_UA")
Faker.seed(42)
random.seed(42)

DB_URL = "postgresql+psycopg2://admin:adminpassword@localhost:5432/taxi_dwh"


# ==========================================
# 1. ВИМІРИ (DIMENSIONS)
# ==========================================
def generate_passengers(num=1000):
    """Пасажири: ~10% NULL email + ~5% дублікатів (для очищення в dbt, ЛР №2)."""
    data = []
    for i in range(1, num + 1):
        data.append({
            "passenger_id": i,
            "full_name": fake.name(),
            "email": fake.email() if random.random() > 0.1 else None,
            "phone": fake.phone_number(),
            "city": fake.city(),
            "registration_date": fake.date_between(start_date="-2y", end_date="today"),
        })
    df = pd.DataFrame(data)
    duplicates = df.sample(frac=0.05, random_state=42)
    return pd.concat([df, duplicates], ignore_index=True)


def generate_drivers(num=100):
    data = []
    for i in range(1, num + 1):
        data.append({
            "driver_id": i,
            "full_name": fake.name(),
            "phone": fake.phone_number(),
            "license_number": fake.bothify(text="??######").upper(),
            "hire_date": fake.date_between(start_date="-5y", end_date="today"),
            "is_active": random.choice([True, True, True, False]),
        })
    return pd.DataFrame(data)


def generate_vehicles(drivers_df):
    """Кожному водієві — один автомобіль (FK -> drivers)."""
    brands = {
        "Toyota": ["Camry", "Corolla", "Prius"],
        "Skoda": ["Octavia", "Rapid", "Superb"],
        "Hyundai": ["Elantra", "Sonata", "Accent"],
        "Renault": ["Logan", "Megane", "Duster"],
        "Volkswagen": ["Passat", "Jetta", "Polo"],
    }
    data = []
    for i, driver_id in enumerate(drivers_df["driver_id"], start=1):
        brand = random.choice(list(brands))
        data.append({
            "vehicle_id": i,
            "driver_id": driver_id,
            "brand": brand,
            "model": random.choice(brands[brand]),
            "license_plate": fake.bothify(text="??####??").upper(),
            "production_year": random.randint(2010, 2024),
            "car_class": random.choice(["economy", "comfort", "business"]),
        })
    return pd.DataFrame(data)


# ==========================================
# 2. ФАКТИ (FACTS)
# ==========================================
def generate_rides(passenger_ids, vehicles_df, num=5000):
    vehicles = vehicles_df[["vehicle_id", "driver_id"]].to_dict("records")
    data = []
    for i in range(1, num + 1):
        veh = random.choice(vehicles)  # авто та його водій узгоджені
        distance = round(random.uniform(1.0, 40.0), 2)
        data.append({
            "ride_id": i,
            "passenger_id": random.choice(passenger_ids),
            "driver_id": veh["driver_id"],
            "vehicle_id": veh["vehicle_id"],
            "pickup_address": fake.street_address(),
            "dropoff_address": fake.street_address(),
            "distance_km": distance,
            "fare": round(50 + distance * random.uniform(8.0, 14.0), 2),
            "ride_start": fake.date_time_between(start_date="-1y", end_date="now"),
            "status": random.choices(
                ["completed", "cancelled", "in_progress"], weights=[85, 10, 5]
            )[0],
        })
    return pd.DataFrame(data)


def generate_driver_ratings(rides_df, num=2000):
    """Оцінки водіїв (аналог reviews): rating 1-5, comment NULL у 20% записів."""
    completed = rides_df[rides_df["status"] == "completed"]
    sampled = completed.sample(n=min(num, len(completed)), random_state=42)
    data = []
    for i, ride in enumerate(sampled.itertuples(index=False), start=1):
        data.append({
            "rating_id": i,
            "ride_id": ride.ride_id,
            "driver_id": ride.driver_id,
            "passenger_id": ride.passenger_id,
            "rating": random.randint(1, 5),
            "comment": fake.sentence() if random.random() > 0.2 else None,
            "rating_date": fake.date_time_between(start_date=ride.ride_start, end_date="now"),
        })
    return pd.DataFrame(data)


# ==========================================
# 3. ЗАВАНТАЖЕННЯ У DWH (схема raw)
# ==========================================
def load_data_to_dwh(tables: dict):
    engine = create_engine(DB_URL)
    with engine.connect() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw;"))
        conn.commit()

    # if_exists='replace' -> Full Load, скрипт ідемпотентний
    for name, df in tables.items():
        print(f"Завантаження {name} ({len(df)} рядків)...")
        with engine.begin() as conn:
            conn.execute(text(f"DROP TABLE IF EXISTS raw.{name} CASCADE"))
        df.to_sql(name, engine, schema="raw", if_exists="replace", index=False)

    print("Дані успішно завантажені у схему 'raw'!")


def run_ingestion():
    """Повний цикл ЛР №1: генерація та завантаження у raw (викликається з Airflow)."""
    df_passengers = generate_passengers()
    df_drivers = generate_drivers()
    df_vehicles = generate_vehicles(df_drivers)

    # Унікальні ID, бо в passengers є штучні дублікати
    unique_passenger_ids = df_passengers["passenger_id"].unique().tolist()
    df_rides = generate_rides(unique_passenger_ids, df_vehicles)
    df_ratings = generate_driver_ratings(df_rides)

    print(
        f"Згенеровано: {len(df_passengers)} passengers, {len(df_drivers)} drivers, "
        f"{len(df_vehicles)} vehicles, {len(df_rides)} rides, {len(df_ratings)} driver_ratings."
    )

    load_data_to_dwh({
        "passengers": df_passengers,
        "drivers": df_drivers,
        "vehicles": df_vehicles,
        "rides": df_rides,
        "driver_ratings": df_ratings,
    })


if __name__ == "__main__":
    run_ingestion()
