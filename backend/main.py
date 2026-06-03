import os
import duckdb
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime

app = FastAPI(
    title="FunnelCraft Enterprise SaaS API",
    description="Operational analytics and diagnostic API serving multi-page business intelligence datasets from DuckDB.",
    version="2.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Resolve DuckDB path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "ecommerce.db")

def get_db_connection():
    return duckdb.connect(DB_PATH, read_only=True)

@app.get("/")
def read_root():
    return {
        "status": "operational",
        "service": "FunnelCraft Enterprise SaaS API",
        "version": "2.0.0",
        "documentation": "/docs",
        "available_pages": [
            "/api/dashboard/overview",
            "/api/dashboard/funnel",
            "/api/dashboard/trends",
            "/api/dashboard/users",
            "/api/dashboard/sessions",
            "/api/dashboard/products",
            "/api/dashboard/channels",
            "/api/dashboard/devices"
        ]
    }

# Help function to format dates as string for JSON serialization
def date_serializer(val):
    if isinstance(val, (datetime, datetime.date)):
        return val.isoformat()
    return str(val)

@app.get("/api/dashboard/overview")
def get_overview(
    device_type: Optional[List[str]] = Query(None),
    marketing_channel: Optional[List[str]] = Query(None)
):
    """
    Returns high-level executive KPIs, compared to previous period.
    Also returns product lists, channel summaries, device counts, and recent activity.
    """
    conn = get_db_connection()
    try:
        # 1. Determine midpoint of the data for current vs previous comparison
        min_ts, max_ts = conn.execute("SELECT MIN(event_timestamp), MAX(event_timestamp) FROM stg_events").fetchone()
        if not min_ts or not max_ts:
            return {"error": "No data in database"}
            
        midpoint_ts = min_ts + (max_ts - min_ts) / 2
        
        # Build filter conditions
        filters = ""
        params = []
        if device_type:
            filters += f" AND device_type IN ({','.join(['?']*len(device_type))})"
            params.extend(device_type)
        if marketing_channel:
            filters += f" AND marketing_channel IN ({','.join(['?']*len(marketing_channel))})"
            params.extend(marketing_channel)
            
        # Helper queries for metrics
        metrics_query = f"""
            WITH session_aggregates AS (
                SELECT 
                    session_id,
                    MIN(event_timestamp) as session_start,
                    MAX(CASE WHEN event_type = 'order_confirmed' THEN 1 ELSE 0 END) as is_converted,
                    SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END) as revenue,
                    COUNT(DISTINCT case when event_type = 'product_view' then product_id end) as views,
                    COUNT(DISTINCT case when event_type = 'add_to_cart' then session_id end) as carts,
                    COUNT(DISTINCT case when event_type = 'checkout' then session_id end) as checkouts
                FROM stg_events
                WHERE 1=1 {filters}
                GROUP BY 1
            )
            SELECT 
                COUNT(DISTINCT session_id) as sessions,
                SUM(is_converted) as conversions,
                SUM(revenue) as revenue,
                SUM(views) as product_views,
                SUM(carts) as add_to_carts,
                SUM(checkouts) as checkouts
            FROM session_aggregates
            WHERE session_start BETWEEN ? AND ?
        """
        
        # Get Current Period Metrics
        curr_params = params.copy()
        curr_params.extend([midpoint_ts, max_ts])
        curr = conn.execute(metrics_query, curr_params).fetchone()
        
        # Get Previous Period Metrics
        prev_params = params.copy()
        prev_params.extend([min_ts, midpoint_ts])
        prev = conn.execute(metrics_query, prev_params).fetchone()
        
        # Format metric values safely
        def calc_kpis(row):
            if not row or row[0] == 0 or row[0] is None:
                return {"sessions": 0, "conversions": 0, "conversion_rate": 0, "revenue": 0, "views": 0, "carts": 0, "checkouts": 0, "aov": 0}
            
            sessions, conversions, revenue, views, carts, checkouts = row
            revenue = round(revenue or 0.0, 2)
            cr = conversions / sessions if sessions > 0 else 0.0
            aov = revenue / conversions if conversions > 0 else 0.0
            return {
                "sessions": sessions or 0,
                "conversions": conversions or 0,
                "conversion_rate": round(cr, 4),
                "revenue": revenue,
                "views": views or 0,
                "carts": carts or 0,
                "checkouts": checkouts or 0,
                "aov": round(aov, 2)
            }
            
        curr_kpis = calc_kpis(curr)
        prev_kpis = calc_kpis(prev)
        
        # Calculate percentage changes
        def pct_change(curr_val, prev_val):
            if not prev_val or prev_val == 0:
                return 0.0
            return round(((curr_val - prev_val) / prev_val), 4)
            
        changes = {
            "sessions": pct_change(curr_kpis["sessions"], prev_kpis["sessions"]),
            "conversions": pct_change(curr_kpis["conversions"], prev_kpis["conversions"]),
            "conversion_rate": pct_change(curr_kpis["conversion_rate"], prev_kpis["conversion_rate"]),
            "revenue": pct_change(curr_kpis["revenue"], prev_kpis["revenue"]),
            "views": pct_change(curr_kpis["views"], prev_kpis["views"]),
            "carts": pct_change(curr_kpis["carts"], prev_kpis["carts"]),
            "checkouts": pct_change(curr_kpis["checkouts"], prev_kpis["checkouts"]),
            "aov": pct_change(curr_kpis["aov"], prev_kpis["aov"])
        }

        # 2. Get Top 5 products
        product_query = f"""
            SELECT 
                product_id,
                MAX(product_category) as category,
                COUNT(DISTINCT CASE WHEN event_type = 'product_view' THEN session_id END) as views,
                COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart' THEN session_id END) as carts,
                COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) as sales,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue
            FROM stg_events
            WHERE 1=1 {filters}
            GROUP BY 1
            ORDER BY revenue DESC
            LIMIT 5
        """
        products = []
        for r in conn.execute(product_query, params).fetchall():
            prod_id, cat, views, carts, sales, rev = r
            cr = sales / views if views > 0 else 0.0
            products.append({
                "product_id": prod_id,
                "category": cat or "Unknown",
                "views": views,
                "carts": carts,
                "sales": sales,
                "revenue": rev,
                "conversion_rate": round(cr, 4)
            })

        # 3. Channel breakdown
        channel_query = f"""
            SELECT 
                marketing_channel,
                COUNT(DISTINCT session_id) as sessions,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue,
                COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) as orders
            FROM stg_events
            WHERE 1=1 {filters}
            GROUP BY 1
            ORDER BY revenue DESC
        """
        channels = []
        for r in conn.execute(channel_query, params).fetchall():
            chan, sess, rev, ords = r
            cr = ords / sess if sess > 0 else 0.0
            channels.append({
                "channel": chan,
                "sessions": sess,
                "revenue": rev,
                "conversion_rate": round(cr, 4)
            })

        # 4. Device breakdown
        device_query = f"""
            SELECT 
                device_type,
                COUNT(DISTINCT session_id) as sessions,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue
            FROM stg_events
            WHERE 1=1 {filters}
            GROUP BY 1
        """
        devices = []
        for r in conn.execute(device_query, params).fetchall():
            devices.append({
                "device": r[0],
                "sessions": r[1],
                "revenue": r[2]
            })

        # 5. Recent Activity Feed
        activity_query = f"""
            SELECT 
                session_id,
                user_id,
                event_timestamp,
                product_id,
                item_revenue
            FROM stg_events
            WHERE event_type = 'order_confirmed' {filters}
            ORDER BY event_timestamp DESC
            LIMIT 10
        """
        activity = []
        for r in conn.execute(activity_query, params).fetchall():
            activity.append({
                "session_id": r[0],
                "user_id": r[1],
                "timestamp": date_serializer(r[2]),
                "product_id": r[3],
                "revenue": r[4]
            })

        # Return full payload
        return {
            "current": curr_kpis,
            "previous": prev_kpis,
            "pct_changes": changes,
            "top_products": products,
            "channels": channels,
            "devices": devices,
            "recent_activity": activity
        }
    finally:
        conn.close()

@app.get("/api/dashboard/funnel")
def get_funnel(
    device_type: Optional[List[str]] = Query(None),
    marketing_channel: Optional[List[str]] = Query(None)
):
    """
    Returns funnel conversion rates, drop-offs, lost users, and lost revenue estimates.
    """
    conn = get_db_connection()
    try:
        filters = ""
        params = []
        if device_type:
            filters += f" AND device_type IN ({','.join(['?']*len(device_type))})"
            params.extend(device_type)
        if marketing_channel:
            filters += f" AND marketing_channel IN ({','.join(['?']*len(marketing_channel))})"
            params.extend(marketing_channel)

        query = f"""
            WITH session_stages AS (
                SELECT 
                    session_id,
                    MAX(CASE WHEN event_type = 'landing_page' THEN 1 ELSE 0 END) as has_landing,
                    MAX(CASE WHEN event_type = 'product_view' THEN 1 ELSE 0 END) as has_view,
                    MAX(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END) as has_cart,
                    MAX(CASE WHEN event_type = 'checkout' THEN 1 ELSE 0 END) as has_checkout,
                    MAX(CASE WHEN event_type = 'order_confirmed' THEN 1 ELSE 0 END) as has_purchase,
                    MAX(price) as viewed_item_price
                FROM stg_events
                WHERE 1=1 {filters}
                GROUP BY 1
            )
            SELECT 
                COUNT(DISTINCT session_id) as total_sessions,
                SUM(CASE WHEN has_view = 1 THEN 1 ELSE 0 END) as view_sessions,
                SUM(CASE WHEN has_view = 1 AND has_cart = 1 THEN 1 ELSE 0 END) as cart_sessions,
                SUM(CASE WHEN has_view = 1 AND has_cart = 1 AND has_checkout = 1 THEN 1 ELSE 0 END) as checkout_sessions,
                SUM(CASE WHEN has_view = 1 AND has_cart = 1 AND has_checkout = 1 AND has_purchase = 1 THEN 1 ELSE 0 END) as purchase_sessions,
                -- Potential revenue losses calculations
                ROUND(SUM(CASE WHEN has_view = 1 AND has_cart = 0 THEN viewed_item_price ELSE 0.0 END), 2) as lost_rev_view_to_cart,
                ROUND(SUM(CASE WHEN has_cart = 1 AND has_checkout = 0 THEN viewed_item_price ELSE 0.0 END), 2) as lost_rev_cart_to_checkout,
                ROUND(SUM(CASE WHEN has_checkout = 1 AND has_purchase = 0 THEN viewed_item_price ELSE 0.0 END), 2) as lost_rev_checkout_to_purchase
            FROM session_stages
        """
        
        res = conn.execute(query, params).fetchone()
        if not res or res[0] == 0:
            return []
            
        total, view, cart, chk, pur, l_view, l_cart, l_chk = res

        # Fetch daily step trends for sparkline charts
        trend_query = f"""
            SELECT 
                CAST(event_timestamp AS DATE) as event_date,
                CAST(COUNT(DISTINCT session_id) AS INTEGER) as total_sessions,
                CAST(COUNT(DISTINCT CASE WHEN event_type = 'product_view' THEN session_id END) AS INTEGER) as view_sessions,
                CAST(COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart' THEN session_id END) AS INTEGER) as cart_sessions,
                CAST(COUNT(DISTINCT CASE WHEN event_type = 'checkout' THEN session_id END) AS INTEGER) as checkout_sessions,
                CAST(COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) AS INTEGER) as purchase_sessions
            FROM stg_events
            WHERE 1=1 {filters}
            GROUP BY 1
            ORDER BY 1
        """
        trend_res = conn.execute(trend_query, params).fetchall()
        
        total_trend = [r[1] for r in trend_res]
        view_trend = [r[2] for r in trend_res]
        cart_trend = [r[3] for r in trend_res]
        chk_trend = [r[4] for r in trend_res]
        pur_trend = [r[5] for r in trend_res]
        
        stages = [
            {"stage_name": "Landing Page", "sessions": total, "lost_revenue": round((total - view) * 110.0, 2), "trend": total_trend},
            {"stage_name": "Product View", "sessions": view, "lost_revenue": l_view or 0.0, "trend": view_trend},
            {"stage_name": "Add to Cart", "sessions": cart, "lost_revenue": l_cart or 0.0, "trend": cart_trend},
            {"stage_name": "Checkout", "sessions": chk, "lost_revenue": l_chk or 0.0, "trend": chk_trend},
            {"stage_name": "Purchase", "sessions": pur, "lost_revenue": 0.0, "trend": pur_trend}
        ]
        
        formatted_stages = []
        for i, stage in enumerate(stages):
            entered = stage["sessions"]
            converted = stages[i+1]["sessions"] if i < len(stages)-1 else entered
            
            stage_conv = converted / entered if entered > 0 else 1.0
            drop_count = entered - converted
            drop_rate = drop_count / entered if entered > 0 else 0.0
            
            formatted_stages.append({
                "stage_name": stage["stage_name"],
                "stage_order": i + 1,
                "users_count": entered,
                "converted_count": converted,
                "conversion_rate": round(stage_conv, 4),
                "drop_off_count": drop_count,
                "drop_off_rate": round(drop_rate, 4),
                "lost_revenue_estimate": stage["lost_revenue"],
                "trend": stage["trend"]
            })
            
        return formatted_stages
    finally:
        conn.close()

@app.get("/api/dashboard/trends")
def get_trends(
    device_type: Optional[List[str]] = Query(None),
    marketing_channel: Optional[List[str]] = Query(None)
):
    """Returns daily and weekly trends of sessions, conversions, revenue, and AOV."""
    conn = get_db_connection()
    try:
        filters = ""
        params = []
        if device_type:
            filters += f" AND device_type IN ({','.join(['?']*len(device_type))})"
            params.extend(device_type)
        if marketing_channel:
            filters += f" AND marketing_channel IN ({','.join(['?']*len(marketing_channel))})"
            params.extend(marketing_channel)

        # Daily trends queried dynamically from stg_events to support filters
        daily_query = f"""
            WITH session_daily AS (
                SELECT 
                    session_id,
                    CAST(event_timestamp AS DATE) as session_date,
                    MAX(CASE WHEN event_type = 'order_confirmed' THEN 1 ELSE 0 END) as is_converted,
                    SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END) as revenue
                FROM stg_events
                WHERE 1=1 {filters}
                GROUP BY 1, 2
            )
            SELECT 
                session_date,
                CAST(COUNT(DISTINCT session_id) AS INTEGER) as sessions,
                CAST(SUM(is_converted) AS INTEGER) as conversions,
                ROUND(SUM(revenue), 2) as revenue,
                ROUND(CASE WHEN SUM(is_converted) > 0 THEN SUM(revenue) / SUM(is_converted) ELSE 0.0 END, 2) as aov,
                ROUND(CASE WHEN COUNT(DISTINCT session_id) > 0 THEN CAST(SUM(is_converted) AS DOUBLE) / COUNT(DISTINCT session_id) ELSE 0.0 END, 4) as conversion_rate
            FROM session_daily
            GROUP BY 1
            ORDER BY 1
        """
        daily_rows = conn.execute(daily_query, params).fetchall()
        daily = []
        for r in daily_rows:
            daily.append({
                "date": str(r[0]),
                "sessions": r[1],
                "conversions": r[2],
                "revenue": r[3],
                "aov": r[4],
                "conversion_rate": r[5]
            })
            
        # Weekly aggregates
        weekly_query = f"""
            WITH session_weekly AS (
                SELECT 
                    session_id,
                    DATE_TRUNC('week', event_timestamp) as week_start,
                    MAX(CASE WHEN event_type = 'order_confirmed' THEN 1 ELSE 0 END) as is_converted,
                    SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END) as revenue
                FROM stg_events
                WHERE 1=1 {filters}
                GROUP BY 1, 2
            )
            SELECT 
                week_start,
                CAST(COUNT(DISTINCT session_id) AS INTEGER) as sessions,
                CAST(SUM(is_converted) AS INTEGER) as conversions,
                ROUND(SUM(revenue), 2) as revenue
            FROM session_weekly
            GROUP BY 1
            ORDER BY week_start
        """
        weekly_rows = conn.execute(weekly_query, params).fetchall()
        weekly = []
        for r in weekly_rows:
            weekly.append({
                "week": str(r[0])[:10],
                "sessions": r[1],
                "conversions": r[2],
                "revenue": r[3]
            })
            
        return {
            "daily": daily,
            "weekly": weekly
        }
    finally:
        conn.close()

@app.get("/api/dashboard/users")
def get_users():
    """Returns unique active users growth and cohort retention grid."""
    conn = get_db_connection()
    try:
        # User growth trend (daily count of unique active users)
        growth_query = """
            SELECT 
                CAST(event_timestamp AS DATE) as event_date,
                COUNT(DISTINCT user_id) as active_users
            FROM stg_events
            GROUP BY 1
            ORDER BY event_date
        """
        growth_rows = conn.execute(growth_query).fetchall()
        growth = []
        for r in growth_rows:
            growth.append({
                "date": str(r[0]),
                "active_users": r[1]
            })

        # Cohort retention query
        cohort_query = """
            WITH user_first_week AS (
                SELECT 
                    user_id,
                    DATE_TRUNC('week', MIN(event_timestamp)) as cohort_week
                FROM stg_events
                GROUP BY 1
            ),
            user_weeks AS (
                SELECT DISTINCT
                    user_id,
                    DATE_TRUNC('week', event_timestamp) as activity_week
                FROM stg_events
            ),
            cohort_sizes AS (
                SELECT 
                    cohort_week,
                    COUNT(DISTINCT user_id) as cohort_size
                FROM user_first_week
                GROUP BY 1
            ),
            retention AS (
                SELECT
                    f.cohort_week,
                    date_diff('week', f.cohort_week, u.activity_week) as week_number,
                    COUNT(DISTINCT u.user_id) as retained_users
                FROM user_first_week f
                JOIN user_weeks u ON f.user_id = u.user_id
                WHERE u.activity_week >= f.cohort_week
                GROUP BY 1, 2
            )
            SELECT 
                r.cohort_week,
                s.cohort_size,
                r.week_number,
                r.retained_users,
                ROUND(CAST(r.retained_users AS DOUBLE) / s.cohort_size, 4) as retention_rate
            FROM retention r
            JOIN cohort_sizes s ON r.cohort_week = s.cohort_week
            ORDER BY r.cohort_week, r.week_number
        """
        cohort_rows = conn.execute(cohort_query).fetchall()
        
        # Build retention matrix formatted for the frontend grid
        cohorts = {}
        for r in cohort_rows:
            c_week = str(r[0])[:10]
            size = r[1]
            w_num = r[2]
            retained = r[3]
            rate = r[4]
            
            if c_week not in cohorts:
                cohorts[c_week] = {
                    "cohort_week": c_week,
                    "cohort_size": size,
                    "retention": {}
                }
            cohorts[c_week]["retention"][f"week_{w_num}"] = rate
            
        return {
            "user_growth": growth,
            "cohorts": list(cohorts.values())
        }
    finally:
        conn.close()

@app.get("/api/dashboard/sessions")
def get_sessions():
    """Returns session summaries, bounce rates, hourly patterns, and timelines."""
    conn = get_db_connection()
    try:
        # Base stats
        base_query = """
            WITH session_logs AS (
                SELECT 
                    session_id,
                    COUNT(*) as event_count,
                    epoch(MAX(event_timestamp) - MIN(event_timestamp)) as duration_sec
                FROM stg_events
                GROUP BY 1
            )
            SELECT 
                COUNT(*) as sessions,
                ROUND(AVG(duration_sec), 1) as avg_duration_sec,
                SUM(CASE WHEN event_count = 1 THEN 1 ELSE 0 END) as bounce_sessions,
                CAST(SUM(CASE WHEN event_count = 1 THEN 1 ELSE 0 END) AS DOUBLE) / COUNT(*) as bounce_rate
            FROM session_logs
        """
        sess, avg_dur, bounces, bounce_r = conn.execute(base_query).fetchone()

        # Hourly active patterns
        hour_query = """
            SELECT 
                EXTRACT(hour FROM event_timestamp) as hour,
                COUNT(DISTINCT session_id) as sessions
            FROM stg_events
            GROUP BY 1
            ORDER BY hour
        """
        hourly = []
        for r in conn.execute(hour_query).fetchall():
            hourly.append({
                "hour": f"{r[0]:02d}:00",
                "sessions": r[1]
            })

        # Session duration brackets
        dur_query = """
            WITH session_durations AS (
                SELECT 
                    session_id,
                    epoch(MAX(event_timestamp) - MIN(event_timestamp)) as duration
                FROM stg_events
                GROUP BY 1
            )
            SELECT 
                CASE 
                    WHEN duration <= 30 THEN '0-30s (Bounce)'
                    WHEN duration <= 120 THEN '30s-2m (Short)'
                    WHEN duration <= 300 THEN '2m-5m (Medium)'
                    ELSE '5m+ (Deep Engagement)'
                END as bracket,
                COUNT(*) as session_count
            FROM session_durations
            GROUP BY 1
            ORDER BY session_count DESC
        """
        brackets = []
        for r in conn.execute(dur_query).fetchall():
            brackets.append({
                "bracket": r[0],
                "sessions": r[1]
            })

        return {
            "total_sessions": sess,
            "avg_duration_seconds": avg_dur,
            "bounce_rate": round(bounce_r, 4),
            "engagement_rate": round(1.0 - bounce_r, 4),
            "hourly_activity": hourly,
            "duration_distribution": brackets
        }
    finally:
        conn.close()

@app.get("/api/dashboard/products")
def get_products():
    """Returns granular product funnel performance analytics."""
    conn = get_db_connection()
    try:
        query = """
            SELECT 
                product_id,
                MAX(product_category) as category,
                COUNT(DISTINCT CASE WHEN event_type = 'product_view' THEN session_id END) as views,
                COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart' THEN session_id END) as carts,
                COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) as purchases,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue
            FROM stg_events
            WHERE product_id IS NOT NULL
            GROUP BY 1
            ORDER BY revenue DESC
        """
        rows = conn.execute(query).fetchall()
        
        products = []
        for r in rows:
            prod_id, cat, views, carts, purchases, revenue = r
            view_to_cart = carts / views if views > 0 else 0.0
            view_to_purchase = purchases / views if views > 0 else 0.0
            
            products.append({
                "product_id": prod_id,
                "category": cat or "Unknown",
                "views": views,
                "carts": carts,
                "purchases": purchases,
                "revenue": revenue,
                "view_to_cart_rate": round(view_to_cart, 4),
                "conversion_rate": round(view_to_purchase, 4)
            })
            
        return products
    finally:
        conn.close()

@app.get("/api/dashboard/channels")
def get_channels():
    """Returns traffic source acquisition efficiency metrics."""
    conn = get_db_connection()
    try:
        query = """
            SELECT 
                marketing_channel,
                COUNT(DISTINCT session_id) as sessions,
                COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) as conversions,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue
            FROM stg_events
            GROUP BY 1
            ORDER BY revenue DESC
        """
        rows = conn.execute(query).fetchall()
        
        channels = []
        for r in rows:
            chan, sess, conv, rev = r
            cr = conv / sess if sess > 0 else 0.0
            
            # Simulated marketing spend & ROI index calculation
            # Paid search/Paid social have high spend, Organic/Direct have very low spend
            spend = 0.0
            if chan == "Paid Search":
                spend = rev * 0.45  # 45% of revenue spent on ads
            elif chan == "Paid Social":
                spend = rev * 0.65  # 65% spent
            elif chan == "Email":
                spend = rev * 0.08  # 8% spent
            else:
                spend = rev * 0.02  # Organic/Direct/Referral have minimal maintenance cost
                
            roi = (rev - spend) / spend if spend > 0 else 0.0
            
            channels.append({
                "channel": chan,
                "sessions": sess,
                "conversions": conv,
                "conversion_rate": round(cr, 4),
                "revenue": rev,
                "simulated_spend": round(spend, 2),
                "roi_index": round(roi, 2)
            })
            
        return channels
    finally:
        conn.close()

@app.get("/api/dashboard/devices")
def get_devices():
    """Returns device, browser, and OS funnel analytics breakdowns."""
    conn = get_db_connection()
    try:
        # Device breakdowns
        dev_query = """
            SELECT 
                device_type,
                COUNT(DISTINCT session_id) as sessions,
                COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) as conversions,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue
            FROM stg_events
            GROUP BY 1
        """
        devices = []
        for r in conn.execute(dev_query).fetchall():
            cr = r[2] / r[1] if r[1] > 0 else 0.0
            devices.append({
                "device": r[0],
                "sessions": r[1],
                "conversions": r[2],
                "conversion_rate": round(cr, 4),
                "revenue": r[3]
            })

        # Browser breakdowns
        brow_query = """
            SELECT 
                browser,
                COUNT(DISTINCT session_id) as sessions,
                COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) as conversions,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue
            FROM stg_events
            GROUP BY 1
            ORDER BY sessions DESC
        """
        browsers = []
        for r in conn.execute(brow_query).fetchall():
            cr = r[2] / r[1] if r[1] > 0 else 0.0
            browsers.append({
                "browser": r[0],
                "sessions": r[1],
                "conversions": r[2],
                "conversion_rate": round(cr, 4),
                "revenue": r[3]
            })

        # Simulated OS mappings based on browser/device configurations
        os_query = """
            SELECT 
                CASE 
                    WHEN device_type = 'Desktop' AND browser = 'Safari' THEN 'macOS'
                    WHEN device_type = 'Desktop' AND browser = 'Edge' THEN 'Windows'
                    WHEN device_type = 'Desktop' THEN 'Windows/Linux'
                    WHEN device_type = 'Mobile' AND browser = 'Safari' THEN 'iOS (iPhone)'
                    WHEN device_type = 'Mobile' AND browser = 'Samsung Internet' THEN 'Android (Samsung)'
                    ELSE 'Android'
                END as os_name,
                COUNT(DISTINCT session_id) as sessions,
                ROUND(SUM(CASE WHEN event_type = 'order_confirmed' THEN item_revenue ELSE 0.0 END), 2) as revenue
            FROM stg_events
            GROUP BY 1
            ORDER BY sessions DESC
        """
        os_data = []
        for r in conn.execute(os_query).fetchall():
            os_data.append({
                "os": r[0],
                "sessions": r[1],
                "revenue": r[2]
            })

        return {
            "devices": devices,
            "browsers": browsers,
            "operating_systems": os_data
        }
    finally:
        conn.close()

@app.get("/api/insights")
def get_insights():
    """Runs analytical queries to auto-detect e-commerce drops and bottlenecks."""
    conn = get_db_connection()
    insights = []
    try:
        # Insight 1: Mobile Safari Checkout bug detection
        safari_query = """
            WITH browser_checkout AS (
                SELECT
                    device_type,
                    browser,
                    COUNT(DISTINCT CASE WHEN event_type = 'checkout' THEN session_id END) as checkout_sessions,
                    COUNT(DISTINCT CASE WHEN event_type = 'payment' THEN session_id END) as payment_sessions,
                    COUNT(DISTINCT CASE WHEN event_type = 'order_confirmed' THEN session_id END) as confirmed_sessions
                FROM stg_events
                GROUP BY 1, 2
            )
            SELECT 
                device_type,
                browser,
                checkout_sessions,
                payment_sessions,
                confirmed_sessions,
                CAST(payment_sessions AS DOUBLE) / NULLIF(checkout_sessions, 0) as chk_to_pay_rate,
                CAST(confirmed_sessions AS DOUBLE) / NULLIF(payment_sessions, 0) as pay_to_conf_rate
            FROM browser_checkout
            WHERE checkout_sessions > 50
        """
        browser_funnels = conn.execute(safari_query).fetchall()
        
        safari_mobile = None
        chrome_mobile = None
        
        for f in browser_funnels:
            dev, brow, chk, pay, conf, chk_pay_r, pay_conf_r = f
            if dev == "Mobile" and brow == "Safari":
                safari_mobile = (chk_pay_r, pay_conf_r)
            elif dev == "Mobile" and brow == "Chrome":
                chrome_mobile = (chk_pay_r, pay_conf_r)
                
        if safari_mobile and chrome_mobile:
            saf_chk_rate, saf_pay_rate = safari_mobile
            chr_chk_rate, chr_pay_rate = chrome_mobile
            
            # If Safari checkout-to-payment is significantly lower
            if saf_chk_rate < 0.40 and chr_chk_rate > 0.70:
                insights.append({
                    "id": "safari_mobile_checkout_bug",
                    "title": "Safari Mobile Checkout Drop-off Detected",
                    "metric": f"Safari Checkout-to-Payment: {saf_chk_rate:.1%} vs Chrome Mobile: {chr_chk_rate:.1%}",
                    "severity": "CRITICAL",
                    "category": "Technical Bug",
                    "description": "Mobile Safari users are dropping off at a critical rate on the checkout stage. Chrome Mobile shows a healthy conversion rate, indicating a platform-specific bug rather than user intent.",
                    "recommendation": "Review browser compatibility on the checkout stage. Inspect JavaScript logs for iOS Safari compatibility. Ensure input elements and payment submission buttons render and trigger click events properly on Mobile Safari viewports."
                })

        # Insight 2: Marketing Channel Paid Social conversion issue
        channel_query = """
            SELECT 
                marketing_channel,
                SUM(total_sessions) as sessions,
                SUM(converted_sessions) as converted,
                CAST(SUM(converted_sessions) AS DOUBLE) / SUM(total_sessions) as conversion_rate
            FROM fct_session_metrics
            GROUP BY 1
        """
        channels = conn.execute(channel_query).fetchall()
        
        social_rate = None
        other_rates_sum = 0
        other_channels_count = 0
        
        for c in channels:
            chan, sess, conv, rate = c
            if chan == "Paid Social":
                social_rate = rate
            else:
                other_rates_sum += rate
                other_channels_count += 1
                
        if social_rate is not None and other_channels_count > 0:
            avg_other = other_rates_sum / other_channels_count
            if social_rate < (avg_other * 0.75): # If Paid Social is 25%+ worse than average
                insights.append({
                    "id": "paid_social_low_conversion",
                    "title": "Paid Social Traffic Underperforming",
                    "metric": f"Paid Social CR: {social_rate:.1%} vs Other Channels Avg: {avg_other:.1%}",
                    "severity": "HIGH",
                    "category": "Marketing Efficiency",
                    "description": "Traffic driven from Paid Social channels converts at a significantly lower rate than search and email channels. Users typically bounce or fail to view more products.",
                    "recommendation": "Review landing page match-rates for paid social traffic. Implement tailored landing pages with high context matching for social ads, and review social ad audience targeting parameters in Meta/TikTok Ads Manager to increase high-intent visitor share."
                })

        # Insight 3: Price Friction for premium items
        price_query = """
            WITH product_views AS (
                SELECT
                    CASE WHEN price > 150 THEN 'Premium (> $150)' ELSE 'Standard (<= $150)' END as price_tier,
                    COUNT(DISTINCT CASE WHEN event_type = 'product_view' THEN session_id END) as views,
                    COUNT(DISTINCT CASE WHEN event_type = 'add_to_cart' THEN session_id END) as carts
                FROM stg_events
                WHERE price IS NOT NULL
                GROUP BY 1
            )
            SELECT 
                price_tier,
                views,
                carts,
                CAST(carts AS DOUBLE) / NULLIF(views, 0) as view_to_cart_rate
            FROM product_views
        """
        tiers = conn.execute(price_query).fetchall()
        
        premium_rate = None
        standard_rate = None
        
        for t in tiers:
            tier, v, c, r = t
            if tier == "Premium (> $150)":
                premium_rate = r
            else:
                standard_rate = r
                
        if premium_rate and standard_rate:
            if premium_rate < (standard_rate * 0.60): # Premium cart conversion is 40%+ lower
                insights.append({
                    "id": "high_price_cart_friction",
                    "title": "High Cart Friction on Premium Products",
                    "metric": f"Premium View-to-Cart CR: {premium_rate:.1%} vs Standard Products: {standard_rate:.1%}",
                    "severity": "MEDIUM",
                    "category": "Pricing & Friction",
                    "description": "Premium priced products experience high friction. While users click and view these products, they add them to the cart at a much lower rate.",
                    "recommendation": "Add buy-now-pay-later (BNPL) payment widgets (e.g., Klarna, Affirm) clearly on product detail pages for items priced over $150. Highlight warranties, free returns, and display high-star customer reviews next to the add-to-cart button to build confidence."
                })
                
        return insights
    finally:
        conn.close()

@app.get("/api/filters")
def get_filter_options():
    conn = get_db_connection()
    try:
        devices = [r[0] for r in conn.execute("SELECT DISTINCT device_type FROM fct_session_metrics WHERE device_type IS NOT NULL").fetchall()]
        channels = [r[0] for r in conn.execute("SELECT DISTINCT marketing_channel FROM fct_session_metrics WHERE marketing_channel IS NOT NULL").fetchall()]
        return {
            "devices": devices,
            "marketing_channels": channels
        }
    finally:
        conn.close()
