with source as (
    select * from {{ source('raw_taxi', 'vehicles') }}
)

select
    vehicle_id,
    driver_id,
    brand,
    model,
    license_plate,
    production_year,
    car_class
from source
-- Очищення: відкидаємо автомобілі з некоректним роком випуску
where production_year is not null
  and production_year between 1990 and extract(year from current_date)
