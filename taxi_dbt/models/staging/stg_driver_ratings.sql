with source as (
    select * from {{ source('raw_taxi', 'driver_ratings') }}
)

select
    rating_id,
    ride_id,
    driver_id,
    passenger_id,
    rating,
    -- Обробка пустих коментарів
    coalesce(comment, 'No comment') as comment,
    cast(rating_date as timestamp) as rating_date
from source
-- Очищення: залишаємо лише коректні оцінки 1-5
where rating between 1 and 5
