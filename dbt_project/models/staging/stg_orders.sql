/*
    Staging model: stg_orders
    Source: raw.orders
    Purpose: Clean, type-cast, and deduplicate raw order records.
    Grain: One row per order_id.
*/

with source as (
    select * from {{ source('raw', 'orders') }}
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by order_id
            order by _loaded_at desc
        ) as _row_num
    from source
),

cleaned as (
    select
        -- Primary key
        cast(order_id as varchar) as order_id,

        -- Foreign keys
        cast(customer_id as varchar) as customer_id,
        cast(product_id as varchar) as product_id,

        -- Order attributes
        cast(quantity as integer) as quantity,
        cast(unit_price as numeric(12, 2)) as unit_price,
        cast(discount_pct as numeric(5, 2)) as coalesce(discount_pct, 0) as discount_pct,
        cast(order_status as varchar) as order_status,
        cast(order_channel as varchar) as order_channel,

        -- Timestamps
        cast(order_date as date) as order_date,
        cast(shipped_date as date) as shipped_date,

        -- Computed
        cast(quantity as numeric) * cast(unit_price as numeric(12, 2)) as gross_amount,

        -- Metadata
        _loaded_at,
        _source_file

    from deduplicated
    where _row_num = 1
)

select * from cleaned
