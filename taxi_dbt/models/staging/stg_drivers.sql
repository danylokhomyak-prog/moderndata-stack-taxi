with source as (
    select * from {{ source('raw_taxi', 'drivers') }}
)

select
    driver_id,
    full_name,
    phone,
    license_number,
    cast(hire_date as date) as hire_date,
    is_active
from source
