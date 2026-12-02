{{ config(materialized='table') }}

with stg_passengers as (
    select * from {{ ref('stg_passengers') }}
)

select
    passenger_id,
    full_name,
    email,
    phone,
    city,
    registration_date
from stg_passengers
