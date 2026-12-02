{{ config(materialized='table') }}

with stg_vehicles as (
    select * from {{ ref('stg_vehicles') }}
)

select
    vehicle_id,
    driver_id,
    brand,
    model,
    license_plate,
    production_year,
    car_class
from stg_vehicles
