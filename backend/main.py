import os
import duckdb
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional

app = FastAPI(
    title="E-Commerce Funnel Analytics API",
    description="Backend API to serve transformed DuckDB data for funnel metrics, daily trends, and automated business insights.",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Resolve DuckDB path relative to this script
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data", "ecommerce.db")

def get_db_connection():
    # Connect in read-only mode to prevent write lock conflicts
    return duckdb.connect(DB_PATH, read_only=True)

@app.get("/")
def read_root():
    return {
        "message": "Welcome to the E-Commerce Funnel Analytics API",
        "documentation": "/docs",
        "endpoints": {
            "summary_metrics": "/api/metrics/summary",
            "funnel_steps": "/api/funnel",
            "daily_trends": "/api/trends",
            "insights": "/api/insights",
            "filters": "/api/filters"
        }
    }

@app.get("/api/metrics/summary")
def get_metrics_summary():
    """Returns overall aggregate metrics: Sessions, Conversions, Conversion Rate, Revenue, AOV, RPS."""
    conn = get_db_connection()
    try:
        query = """
            SELECT 
                CAST(SUM(total_sessions) AS INTEGER) as total_sessions,
                CAST(SUM(converted_sessions) AS INTEGER) as converted_sessions,
                CASE WHEN SUM(total_sessions) > 0 
                     THEN CAST(SUM(converted_sessions) AS DOUBLE) / SUM(total_sessions) 
                     ELSE 0.0 
                END as overall_conversion_rate,
                ROUND(SUM(total_revenue), 2) as total_revenue,
                CASE WHEN SUM(converted_sessions) > 0 
                     THEN ROUND(SUM(total_revenue) / SUM(converted_sessions), 2) 
                     ELSE 0.0 
                END as average_order_value,
                CASE WHEN SUM(total_sessions) > 0 
                     THEN ROUND(SUM(total_revenue) / SUM(total_sessions), 2) 
                     ELSE 0.0 
                END as revenue_per_session
            FROM fct_session_metrics
        """
        res = conn.execute(query).fetchone()
        return {
            "total_sessions": res[0],
            "converted_sessions": res[1],
            "overall_conversion_rate": res[2],
            "total_revenue": res[3],
            "average_order_value": res[4],
            "revenue_per_session": res[5]
        }
    finally:
        conn.close()

@app.get("/api/funnel")
def get_funnel_steps(
    device_type: Optional[List[str]] = Query(None),
    marketing_channel: Optional[List[str]] = Query(None)
):
    """
    Returns funnel stage conversion and drop-off numbers.
    Supports dynamic filtering by device_type and marketing_channel.
    """
    conn = get_db_connection()
    try:
        # Build base SQL query
        query = """
            SELECT 
                stage_name,
                stage_order,
                CAST(SUM(sessions_entered) AS INTEGER) as sessions_entered,
                CAST(SUM(sessions_converted) AS INTEGER) as sessions_converted
            FROM fct_funnel_steps
            WHERE 1=1
        """
        params = []
        
        if device_type:
            placeholders = ",".join(["?"] * len(device_type))
            query += f" AND device_type IN ({placeholders})"
            params.extend(device_type)
            
        if marketing_channel:
            placeholders = ",".join(["?"] * len(marketing_channel))
            query += f" AND marketing_channel IN ({placeholders})"
            params.extend(marketing_channel)
            
        query += " GROUP BY stage_name, stage_order ORDER BY stage_order"
        
        raw_rows = conn.execute(query, params).fetchall()
        
        # Format metrics and calculate percentages in python to handle empty states cleanly
        funnel_steps = []
        for row in raw_rows:
            stage_name, stage_order, entered, converted = row
            conv_rate = (converted / entered) if entered > 0 else 0.0
            drop_count = entered - converted
            drop_rate = (drop_count / entered) if entered > 0 else 0.0
            
            funnel_steps.append({
                "stage_name": stage_name,
                "stage_order": stage_order,
                "sessions_entered": entered,
                "sessions_converted": converted,
                "conversion_rate": round(conv_rate, 4),
                "drop_off_count": drop_count,
                "drop_off_rate": round(drop_rate, 4)
            })
            
        return funnel_steps
    finally:
        conn.close()

@app.get("/api/trends")
def get_trends():
    """Returns daily trend data for time-series charts."""
    conn = get_db_connection()
    try:
        query = """
            SELECT 
                session_date,
                CAST(total_sessions AS INTEGER) as total_sessions,
                CAST(converted_sessions AS INTEGER) as converted_sessions,
                ROUND(daily_conversion_rate, 4) as daily_conversion_rate,
                ROUND(total_revenue, 2) as total_revenue,
                ROUND(average_order_value, 2) as average_order_value,
                ROUND(revenue_per_session, 2) as revenue_per_session
            FROM fct_daily_performance
            ORDER BY session_date
        """
        rows = conn.execute(query).fetchall()
        
        trends = []
        for r in rows:
            trends.append({
                "date": str(r[0]),
                "sessions": r[1],
                "conversions": r[2],
                "conversion_rate": r[3],
                "revenue": r[4],
                "aov": r[5],
                "rps": r[6]
            })
        return trends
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

# Extra lookup endpoints to populate dropdown filters on the frontend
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
