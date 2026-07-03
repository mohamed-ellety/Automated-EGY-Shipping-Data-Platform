-- Configuration Block to turn this model into a true Incremental table
{{
    config(
        materialized='incremental',
        unique_key='performance_date_key'
    )
}}

with shipping_data as (
    select * from {{ ref('stg_shipping_data') }}
    
    -- If this is not the first run, only look at orders newer than the max date already in our warehouse
    {% if is_incremental() %}
        where cast(order_date as date) >= (select max(performance_date) from {{ this }})
    {% endif %}
),

driver_daily_aggregates as (
    select
        -- Generate a unique key for each row to update it safely if data changes
        concat(cast(order_date as date), '_', driver_id) as performance_date_key,
        cast(order_date as date) as performance_date,
        driver_id,
        -- Business KPIs Calculations
        count(order_id) as total_assigned_orders,
        sum(case when order_status = 'Delivered' then 1 else 0 end) as successful_deliveries,
        sum(case when order_status = 'Returned' then 1 else 0 end) as returned_orders,
        sum(case when order_status = 'Canceled' then 1 else 0 end) as canceled_orders,
        -- Success Rate Percentage
        round(
            (sum(case when order_status = 'Delivered' then 1 else 0 end) * 100.0) / count(order_id), 
            2
        ) as delivery_success_rate,
        -- Financial Metrics
        sum(case when order_status = 'Delivered' then shipping_fees else 0 end) as total_earned_shipping_fees,
        sum(case when order_status = 'Delivered' then cod_amount else 0 end) as total_collected_cash
    from shipping_data
    group by 1, 2, 3
)

select * from driver_daily_aggregates