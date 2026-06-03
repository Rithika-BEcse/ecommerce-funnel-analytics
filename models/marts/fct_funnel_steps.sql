with session_stages as (
    select
        session_id,
        device_type,
        marketing_channel,
        max(case when event_type = 'landing_page' then 1 else 0 end) as has_landing_page,
        max(case when event_type = 'product_view' then 1 else 0 end) as has_product_view,
        max(case when event_type = 'add_to_cart' then 1 else 0 end) as has_add_to_cart,
        max(case when event_type = 'checkout' then 1 else 0 end) as has_checkout,
        max(case when event_type = 'payment' then 1 else 0 end) as has_payment,
        max(case when event_type = 'order_confirmed' then 1 else 0 end) as has_order_confirmed
    from {{ ref('stg_events') }}
    group by 1, 2, 3
),

segmented_counts as (
    select
        device_type,
        marketing_channel,
        sum(case when has_landing_page = 1 then 1 else 0 end) as s1_entered,
        sum(case when has_landing_page = 1 and has_product_view = 1 then 1 else 0 end) as s2_entered,
        sum(case when has_landing_page = 1 and has_product_view = 1 and has_add_to_cart = 1 then 1 else 0 end) as s3_entered,
        sum(case when has_landing_page = 1 and has_product_view = 1 and has_add_to_cart = 1 and has_checkout = 1 then 1 else 0 end) as s4_entered,
        sum(case when has_landing_page = 1 and has_product_view = 1 and has_add_to_cart = 1 and has_checkout = 1 and has_payment = 1 then 1 else 0 end) as s5_entered,
        sum(case when has_landing_page = 1 and has_product_view = 1 and has_add_to_cart = 1 and has_checkout = 1 and has_payment = 1 and has_order_confirmed = 1 then 1 else 0 end) as s5_converted
    from session_stages
    group by 1, 2
),

unpivoted_stages as (
    select
        device_type,
        marketing_channel,
        'Landing page -> Product view' as stage_name,
        1 as stage_order,
        s1_entered as sessions_entered,
        s2_entered as sessions_converted
    from segmented_counts

    union all

    select
        device_type,
        marketing_channel,
        'Product view -> Add to cart' as stage_name,
        2 as stage_order,
        s2_entered as sessions_entered,
        s3_entered as sessions_converted
    from segmented_counts

    union all

    select
        device_type,
        marketing_channel,
        'Add to cart -> Checkout' as stage_name,
        3 as stage_order,
        s3_entered as sessions_entered,
        s4_entered as sessions_converted
    from segmented_counts

    union all

    select
        device_type,
        marketing_channel,
        'Checkout -> Payment' as stage_name,
        4 as stage_order,
        s4_entered as sessions_entered,
        s5_entered as sessions_converted
    from segmented_counts

    union all

    select
        device_type,
        marketing_channel,
        'Payment -> Order confirmed' as stage_name,
        5 as stage_order,
        s5_entered as sessions_entered,
        s5_converted as sessions_converted
    from segmented_counts
),

metrics as (
    select
        device_type,
        marketing_channel,
        stage_name,
        stage_order,
        sessions_entered,
        sessions_converted,
        case when sessions_entered > 0 then cast(sessions_converted as double) / sessions_entered else 0.0 end as conversion_rate,
        (sessions_entered - sessions_converted) as drop_off_count,
        case when sessions_entered > 0 then cast(sessions_entered - sessions_converted as double) / sessions_entered else 0.0 end as drop_off_rate
    from unpivoted_stages
)

select * from metrics
order by device_type, marketing_channel, stage_order
