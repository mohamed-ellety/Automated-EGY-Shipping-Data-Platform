{{
    config(
        materialized='incremental',
        unique_key='order_id'
    )
}}

-- This is the staging model that reads raw CSV files from MinIO directly via DuckDB
-- It acts as an incremental table to clean, cast types, and load new files only

with raw_shipping_data as (
    select
        -- Read the source CSV filename to track files in incremental loads
        filename as csv_file_name,

        -- Cast string IDs and names
        cast(order_id as varchar) as order_id,
        cast(client_name as varchar) as client_name,
        cast(customer_governorate as varchar) as governorate,
        cast(driver_id as varchar) as driver_id,
        cast(order_status as varchar) as order_status,

        -- Safe conversion using try_cast to properly handle empty or invalid timestamps
        try_cast(order_date as timestamp) as order_date,
        try_cast(pickup_date as timestamp) as pickup_date,
        try_cast(delivery_date as timestamp) as delivery_date,

        -- Cast numeric financial values
        cast(shipping_fees as integer) as shipping_fees,
        cast(cod_amount as numeric(10, 2)) as cod_amount

    -- Read all CSV files inside the bucket using wildcards (*) and enable filename tracking
    from read_csv_auto('s3://egy-shipping/shipping_data_*.csv', filename=true)
)

select * from raw_shipping_data

-- Incremental filter: Only process data from CSV files that haven't been loaded yet
{% if is_incremental() %}
    where csv_file_name not in (select distinct csv_file_name from {{ this }})
{% endif %}