/*
    Mart model: dim_products
    Purpose: Product dimension with sales performance metrics.
    Grain: One row per product_id (SCD Type 1 — current state only).
*/

with products as (
    select * from {{ ref('stg_products') }}
),

sales_metrics as (
    select
        product_id,
        count(distinct order_id) as total_orders,
        sum(quantity) as total_units_sold,
        round(sum(net_amount), 2) as total_revenue,
        round(avg(net_amount), 2) as avg_order_value,
        min(order_date) as first_sale_date,
        max(order_date) as last_sale_date,
        count(distinct customer_id) as unique_buyers
    from {{ ref('int_orders_enriched') }}
    where order_status not in ('cancelled', 'refunded')
    group by product_id
),

final as (
    select
        p.product_id,
        p.product_name,
        p.category,
        p.subcategory,
        p.unit_price as current_price,
        p.cost_price,
        round(p.unit_price - p.cost_price, 2) as margin,
        round((p.unit_price - p.cost_price) / nullif(p.unit_price, 0) * 100, 1) as margin_pct,
        p.supplier,
        p.is_active,

        coalesce(sm.total_orders, 0) as total_orders,
        coalesce(sm.total_units_sold, 0) as total_units_sold,
        coalesce(sm.total_revenue, 0) as total_revenue,
        coalesce(sm.avg_order_value, 0) as avg_order_value,
        sm.first_sale_date,
        sm.last_sale_date,
        coalesce(sm.unique_buyers, 0) as unique_buyers

    from products p
    left join sales_metrics sm on p.product_id = sm.product_id
)

select * from final
