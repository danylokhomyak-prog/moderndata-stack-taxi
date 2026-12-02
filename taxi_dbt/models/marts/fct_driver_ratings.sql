{{ config(materialized='table') }}

with stg_driver_ratings as (
    select * from {{ ref('stg_driver_ratings') }}
),

fct_rides as (
    select ride_id from {{ ref('fct_rides') }}
)

select
    dr.rating_id,
    dr.ride_id,
    dr.driver_id,
    dr.passenger_id,
    dr.rating,
    dr.comment,
    dr.rating_date
from stg_driver_ratings dr
join fct_rides r on dr.ride_id = r.ride_id
