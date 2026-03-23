/*
    Intermediate model: int_orders_enriched
    Purpose: Join orders with customer and product data for downstream analytics.
    Grain: One row per order_id.
*/

with orders as (
    select * from {{ ref('stg_orders') }}
),

customers as (
    select * from {{ ref('stg_customers') }}
),

products as (
    select * from {{ ref('stg_products') }}
),

payments as (
    select
        order_id,
        sum(payment_amount) as total_paid,
        count(*) as payment_count,
        max(payment_date) as last_payment_date,
        bool_or(payment_status = 'failed') as has_failed_payment
    from {{ ref('stg_payments') }}
    group by order_id
),

enriched as (
    select
        -- Order details
        o.order_id,
        o.order_date,
        o.shipped_date,
        o.order_status,
        o.order_channel,
        o.quantity,
        o.unit_price,
        o.discount_pct,
        o.gross_amount,

        -- Computed financials
        o.gross_amount * (1 - coalesce(o.discount_pct, 0) / 100.0) as net_amount,

        -- Customer details
        o.customer_id,
        c.first_name || ' ' || c.last_name as customer_name,
        c.email as customer_email,
        c.country_code,
        c.segment as customer_segment,
        c.customer_created_at,

        -- Product details
        o.product_id,
        p.product_name,
        p.category as product_category,
        p.subcategory as product_subcategory,

        -- Payment details
        coalesce(pay.total_paid, 0) as total_paid,
        coalesce(pay.payment_count, 0) as payment_count,
        pay.last_payment_date,
        coalesce(pay.has_failed_payment, false) as has_failed_payment,

        -- Derived flags
        case
            when o.shipped_date is null and o.order_status not in ('cancelled', 'refunded')
            then true else false
        end as is_pending_shipment,
        o.order_date - c.customer_created_at::date as days_since_signup

    from orders o
    left join customers c on o.customer_id = c.customer_id
    left join products p on o.product_id = p.product_id
    left join payments pay on o.order_id = pay.order_id
)

select * from enriched
