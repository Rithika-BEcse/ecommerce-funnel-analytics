with session_level as (
    select
        session_id,
        device_type,
        marketing_channel,
        max(case when event_type = 'order_confirmed' then 1 else 0 end) as is_converted,
        sum(case when event_type = 'order_confirmed' then item_revenue else 0.0 end) as revenue
    from {{ ref('stg_events') }}
    group by 1, 2, 3
),

segmented_metrics as (
    select
        device_type,
        marketing_channel,
        count(distinct session_id) as total_sessions,
        sum(is_converted) as converted_sessions,
        cast(sum(is_converted) as double) / count(distinct session_id) as overall_conversion_rate,
        sum(revenue) as total_revenue,
        case 
            when sum(is_converted) > 0 then sum(revenue) / sum(is_converted)
            else 0.0 
        end as average_order_value,
        sum(revenue) / count(distinct session_id) as revenue_per_session
    from session_level
    group by 1, 2
)

select * from segmented_metrics
order by device_type, marketing_channel
