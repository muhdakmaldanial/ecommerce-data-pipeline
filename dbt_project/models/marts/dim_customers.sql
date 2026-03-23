/*
    Mart model: dim_customers
    Purpose: Customer dimension with lifetime metrics.
    Grain: One row per customer_id (current state).
    Pattern: Computed SCD — derives customer lifecycle from order history.
*/

with customers as (
    select * from {{ ref('stg_customers') }}
),

order_metrics as (
    select
        customer_id,
        count(distinct order_id) as lifetime_orders,
        sum(net_amount) as lifetime_revenue,
        avg(net_amount) as avg_order_value,
        min(order_date) as first_order_date,
        max(order_date) as most_recent_order_date,
        count(distinct product_category) as unique_categories_purchased,
        sum(case when order_status = 'refunded' then 1 else 0 end) as refund_count
    from {{ ref('int_orders_enriched') }}
    group by customer_id
),

final as (
    select
        -- Keys
        c.customer_id,

        -- Attributes
        c.first_name,
        c.last_name,
        c.first_name || ' ' || c.last_name as full_name,
        c.email,
        c.country_code,
        c.segment,
        c.customer_created_at,

        -- Lifetime metrics
        coalesce(om.lifetime_orders, 0) as lifetime_orders,
        coalesce(om.lifetime_revenue, 0) as lifetime_revenue,
        coalesce(om.avg_order_value, 0) as avg_order_value,
        om.first_order_date,
        om.most_recent_order_date,
        coalesce(om.unique_categories_purchased, 0) as unique_categories_purchased,
        coalesce(om.refund_count, 0) as refund_count,

        -- Derived segments
        case
            when om.lifetime_orders is null then 'never_purchased'
            when om.lifetime_orders = 1 then 'one_time'
            when om.lifetime_orders between 2 and 5 then 'repeat'
            when om.lifetime_orders > 5 then 'loyal'
        end as purchase_frequency_tier,

        case
            when om.lifetime_revenue is null then 'no_revenue'
            when om.lifetime_revenue < 100 then 'low_value'
            when om.lifetime_revenue < 500 then 'mid_value'
            when om.lifetime_revenue < 2000 then 'high_value'
            else 'vip'
        end as revenue_tier,

        -- Activity flags
        case
            when om.most_recent_order_date >= current_date - interval '90 days'
            then true else false
        end as is_active_90d,

        current_date - om.most_recent_order_date as days_since_last_order

    from customers c
    left join order_metrics om on c.customer_id = om.customer_id
)

select * from final
