/*
    Staging model: stg_payments
    Source: raw.payments
    Purpose: Clean and validate payment transaction records.
    Grain: One row per payment_id.
*/

with source as (
    select * from {{ source('raw', 'payments') }}
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by payment_id
            order by _loaded_at desc
        ) as _row_num
    from source
),

cleaned as (
    select
        cast(payment_id as varchar)         as payment_id,
        cast(order_id as varchar)           as order_id,
        cast(payment_amount as numeric(12, 2)) as payment_amount,
        lower(trim(payment_method))         as payment_method,
        lower(trim(payment_status))         as payment_status,
        cast(payment_date as date)          as payment_date,
        _loaded_at,
        _source_file
    from deduplicated
    where _row_num = 1
)

select * from cleaned
