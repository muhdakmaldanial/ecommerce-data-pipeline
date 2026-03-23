/*
    Staging model: stg_products
    Source: raw.products
    Purpose: Clean product catalog records.
    Grain: One row per product_id.
*/

with source as (
    select * from {{ source('raw', 'products') }}
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by product_id
            order by _loaded_at desc
        ) as _row_num
    from source
),

cleaned as (
    select
        cast(product_id as varchar)     as product_id,
        trim(product_name)              as product_name,
        trim(category)                  as category,
        trim(subcategory)               as subcategory,
        cast(unit_price as numeric(12, 2)) as unit_price,
        cast(cost_price as numeric(12, 2)) as cost_price,
        trim(supplier)                  as supplier,
        cast(is_active as boolean)      as is_active,
        _loaded_at,
        _source_file
    from deduplicated
    where _row_num = 1
)

select * from cleaned
