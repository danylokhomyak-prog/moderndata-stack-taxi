-- У raw.passengers є ~5% дублікатів (з ЛР №1): залишаємо по одному запису на passenger_id
with source as (
    select * from {{ source('raw_taxi', 'passengers') }}
),

deduplicated as (
    select
        *,
        row_number() over (partition by passenger_id order by registration_date) as rn
    from source
),

renamed_and_cleaned as (
    select
        passenger_id,
        full_name,
        -- Обробка пустих email-ів
        coalesce(email, 'unknown@example.com') as email,
        phone,
        city,
        cast(registration_date as date) as registration_date
    from deduplicated
    where rn = 1
)

select * from renamed_and_cleaned
