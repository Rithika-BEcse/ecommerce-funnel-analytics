with source as (
    select * from {{ source('ecom_source', 'raw_events') }}
),

renamed as (
    select
        event_id,
        session_id,
        user_id,
        cast(timestamp as timestamp) as event_timestamp,
        lower(event_type) as event_type,
        coalesce(device_type, 'Unknown') as device_type,
        coalesce(browser, 'Unknown') as browser,
        coalesce(marketing_channel, 'Direct') as marketing_channel,
        product_id,
        category as product_category,
        cast(price as double) as price,
        coalesce(cast(quantity as integer), 0) as quantity,
        coalesce(cast(price as double) * coalesce(cast(quantity as integer), 0), 0.0) as item_revenue
    from source
)

select * from renamed
