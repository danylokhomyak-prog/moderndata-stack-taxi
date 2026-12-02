{{ config(materialized='table') }}

with stg_rides as (
    select * from {{ ref('stg_rides') }}
),

stg_passengers as (
    select * from {{ ref('stg_passengers') }}
),

stg_vehicles as (
    select * from {{ ref('stg_vehicles') }}
)

select
    r.ride_id,
    r.passenger_id,
    r.driver_id,
    r.vehicle_id,
    v.car_class,
    r.distance_km,
    r.fare,
    -- Аналог total_amount: вартість за кілометр
    round((r.fare / nullif(r.distance_km, 0))::numeric, 2) as fare_per_km,
    r.status,
    r.created_at
from stg_rides r
-- Data Integrity: беремо лише поїздки існуючих пасажирів та авто
join stg_passengers p on r.passenger_id = p.passenger_id
join stg_vehicles v on r.vehicle_id = v.vehicle_id
