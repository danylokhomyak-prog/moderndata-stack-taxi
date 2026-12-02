{{ config(materialized='table') }}

with stg_drivers as (
    select * from {{ ref('stg_drivers') }}
)

select
    driver_id,
    full_name,
    phone,
    license_number,
    hire_date,
    is_active
from stg_drivers
