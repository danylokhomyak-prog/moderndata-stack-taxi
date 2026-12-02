with source as (
    select * from {{ source('raw_taxi', 'rides') }}
)

select
    ride_id,
    passenger_id,
    driver_id,
    vehicle_id,
    pickup_address,
    dropoff_address,
    distance_km,
    -- Очищення: вартість не може бути від'ємною
    case when fare < 0 then 0 else fare end as fare,
    cast(ride_start as timestamp) as created_at,
    status
from source
