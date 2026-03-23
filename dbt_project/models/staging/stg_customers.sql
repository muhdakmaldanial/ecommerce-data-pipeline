/*
    Staging model: stg_customers
    Source: raw.customers
    Purpose: Clean and standardize customer records.
    Grain: One row per customer_id.
*/

with source as (
    select * from {{ source('raw', 'customers') }}
),

deduplicated as (
    select
        *,
        row_number() over (
            partition by customer_id
            order by _loaded_at desc
        ) as _row_num
    from source
),

cleaned as (
    select
        cast(customer_id as varchar)            as customer_id,
        trim(lower(email))                      as email,
        initcap(trim(first_name))               as first_name,
        initcap(trim(last_name))                as last_name,
        upper(trim(country_code))               as country_code,
        cast(created_at as timestamp)           as customer_created_at,
        cast(segment as varchar)                as segment,
        _loaded_at,
        _source_file
    from deduplicated
    where _row_num = 1
)

select * from cleaned
