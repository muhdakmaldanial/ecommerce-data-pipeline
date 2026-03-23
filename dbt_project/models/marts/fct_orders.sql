/*
    Mart model: fct_orders
    Purpose: Core fact table for order-level analytics.
    Grain: One row per order_id.
    Consumers: BI dashboards, ad-hoc analytics, revenue reporting.
*/

with orders_enriched as (
    select * from {{ ref('int_orders_enriched') }}
),

final as (
    select
        -- Keys
        order_id,
        customer_id,
        product_id,

        -- Dimensions (for quick filtering without joins)
        order_date,
        shipped_date,
        order_status,
        order_channel,
        customer_segment,
        product_category,
        product_subcategory,
        country_code,

        -- Measures
        quantity,
        unit_price,
        discount_pct,
        gross_amount,
        net_amount,
        total_paid,

        -- Derived metrics
        net_amount - total_paid as outstanding_balance,
        case when total_paid >= net_amount then true else false end as is_fully_paid,
        shipped_date - order_date as days_to_ship,
        payment_count,
        has_failed_payment,
        is_pending_shipment,

        -- Time dimensions
        extract(year from order_date) as order_year,
        extract(month from order_date) as order_month,
        extract(dow from order_date) as order_day_of_week,
        to_char(order_date, 'YYYY-Q') as order_quarter

    from orders_enriched
    where order_status != 'cancelled'  -- Exclude cancelled from fact table
)

select * from final
