/*
    Mart model: fct_revenue_daily
    Purpose: Daily revenue aggregations by product category.
    Grain: One row per (order_date, product_category).
    Consumers: Revenue dashboards, daily KPI reports.
*/

with orders as (
    select * from {{ ref('int_orders_enriched') }}
    where order_status not in ('cancelled', 'refunded')
),

daily_revenue as (
    select
        order_date,
        product_category,
        count(distinct order_id) as order_count,
        count(distinct customer_id) as unique_customers,
        sum(quantity) as units_sold,
        round(sum(net_amount), 2) as total_revenue,
        round(sum(gross_amount), 2) as total_gross_revenue,
        round(sum(gross_amount) - sum(net_amount), 2) as total_discount,
        round(avg(net_amount), 2) as avg_order_value,
        round(min(net_amount), 2) as min_order_value,
        round(max(net_amount), 2) as max_order_value,

        -- Time dimensions
        extract(year from order_date) as revenue_year,
        extract(month from order_date) as revenue_month,
        extract(dow from order_date) as day_of_week,
        to_char(order_date, 'YYYY-Q') as revenue_quarter

    from orders
    group by order_date, product_category
)

select * from daily_revenue
