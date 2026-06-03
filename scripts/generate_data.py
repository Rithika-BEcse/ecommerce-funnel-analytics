import csv
import os
import random
import uuid
from datetime import datetime, timedelta

def generate_ecommerce_data(num_sessions=15000, days=30):
    start_date = datetime.now() - timedelta(days=days)
    
    # Configuration
    channels = ["Direct", "Organic Search", "Paid Search", "Paid Social", "Email", "Referral"]
    channel_weights = [0.15, 0.25, 0.20, 0.20, 0.15, 0.05]
    
    devices = ["Desktop", "Mobile", "Tablet"]
    device_weights = [0.45, 0.50, 0.05]
    
    # Browser mappings by device
    desktop_browsers = ["Chrome", "Firefox", "Safari", "Edge"]
    desktop_browser_weights = [0.65, 0.15, 0.10, 0.10]
    
    mobile_browsers = ["Chrome", "Safari", "Samsung Internet"]
    mobile_browser_weights = [0.55, 0.40, 0.05]
    
    tablet_browsers = ["Safari", "Chrome"]
    tablet_browser_weights = [0.70, 0.30]
    
    # Products catalog
    products = [
        {"id": "prod_001", "name": "Wireless Headphones", "category": "Electronics", "price": 89.99},
        {"id": "prod_002", "name": "Smart Watch", "category": "Electronics", "price": 199.99}, # High priced
        {"id": "prod_003", "name": "Leather Wallet", "category": "Apparel", "price": 45.00},
        {"id": "prod_004", "name": "Running Shoes", "category": "Apparel", "price": 120.00},
        {"id": "prod_005", "name": "Coffee Maker", "category": "Home", "price": 79.99},
        {"id": "prod_006", "name": "Ergonomic Office Chair", "category": "Home", "price": 249.99}, # High priced
        {"id": "prod_007", "name": "Moisturizing Cream", "category": "Beauty", "price": 29.99},
        {"id": "prod_008", "name": "Premium Sunglasses", "category": "Luxury", "price": 175.00}, # High priced & Luxury
        {"id": "prod_009", "name": "Mechanical Keyboard", "category": "Electronics", "price": 110.00},
        {"id": "prod_010", "name": "Designer Backpack", "category": "Luxury", "price": 299.99} # High priced & Luxury
    ]
    
    events = []
    
    # Generate unique user pool
    user_pool = [str(uuid.uuid4())[:8] for _ in range(num_sessions // 2)]
    
    for i in range(num_sessions):
        session_id = str(uuid.uuid4())[:12]
        user_id = random.choice(user_pool)
        
        # Determine session characteristics
        channel = random.choices(channels, weights=channel_weights)[0]
        device = random.choices(devices, weights=device_weights)[0]
        
        if device == "Desktop":
            browser = random.choices(desktop_browsers, weights=desktop_browser_weights)[0]
        elif device == "Mobile":
            browser = random.choices(mobile_browsers, weights=mobile_browser_weights)[0]
        else:
            browser = random.choices(tablet_browsers, weights=tablet_browser_weights)[0]
            
        # Select product for this session
        product = random.choice(products)
        quantity = random.choices([1, 2, 3], weights=[0.85, 0.12, 0.03])[0]
        
        # Timing
        session_start = start_date + timedelta(
            days=random.randint(0, days - 1),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59)
        )
        
        # Base transition probabilities (State transition)
        # Stage 1: Landing Page -> Product View
        # Stage 2: Product View -> Add to Cart
        # Stage 3: Add to Cart -> Checkout
        # Stage 4: Checkout -> Payment
        # Stage 5: Payment -> Order Confirmed
        
        p1_landing_to_product = 0.75
        p2_product_to_cart = 0.45
        p3_cart_to_checkout = 0.55
        p4_checkout_to_payment = 0.85
        p5_payment_to_confirmed = 0.95
        
        # 1. Modify probability based on Traffic Source / marketing channel
        # e.g., Paid Social has high bounce rates, meaning lower landing page engagement
        if channel == "Paid Social":
            p1_landing_to_product = 0.45  # Low landing page engagement
            
        # 2. Modify based on Price Friction (Luxury items / high prices)
        if product["category"] == "Luxury" or product["price"] > 150:
            p2_product_to_cart = 0.22  # Harder to get them to add to cart
            
        # 3. Simulate a mobile safari checkout bug!
        # Mobile + Safari users experience a high drop off at the payment step
        is_safari_mobile_bug = (device == "Mobile" and browser == "Safari")
        if is_safari_mobile_bug:
            p4_checkout_to_payment = 0.25  # High drop-off at payment entry
            p5_payment_to_confirmed = 0.35  # High drop-off at payment completion
            
        # Generate event sequence
        current_time = session_start
        
        stages = ["landing_page", "product_view", "add_to_cart", "checkout", "payment", "order_confirmed"]
        probs = [1.0, p1_landing_to_product, p2_product_to_cart, p3_cart_to_checkout, p4_checkout_to_payment, p5_payment_to_confirmed]
        
        reached_stage = 0
        for stage_idx in range(len(stages)):
            if stage_idx == 0:
                reached_stage = 0
            else:
                # Decide if user transitions to next stage
                if random.random() < probs[stage_idx]:
                    reached_stage = stage_idx
                else:
                    break
        
        # Generate the event records for reached stages
        for stage_idx in range(reached_stage + 1):
            stage = stages[stage_idx]
            
            # Timestamp increments slightly per page view
            current_time += timedelta(seconds=random.randint(15, 180))
            
            # Attach product information to steps relevant to product interaction onwards
            # (or for all events to simplify tracking product-affinity through the funnel)
            prod_id = product["id"] if stage_idx >= 1 else None
            prod_cat = product["category"] if stage_idx >= 1 else None
            prod_price = product["price"] if stage_idx >= 1 else None
            prod_qty = quantity if stage_idx >= 2 else None  # From add_to_cart onwards
            
            event = {
                "event_id": str(uuid.uuid4()),
                "session_id": session_id,
                "user_id": user_id,
                "timestamp": current_time.strftime("%Y-%m-%d %H:%M:%S"),
                "event_type": stage,
                "device_type": device,
                "browser": browser,
                "marketing_channel": channel,
                "product_id": prod_id,
                "category": prod_cat,
                "price": prod_price,
                "quantity": prod_qty
            }
            events.append(event)
            
    # Sort events by timestamp
    events.sort(key=lambda x: x["timestamp"])
    
    # Save to CSV
    os.makedirs("data", exist_ok=True)
    csv_file = os.path.join("data", "raw_events.csv")
    
    fieldnames = [
        "event_id", "session_id", "user_id", "timestamp", "event_type",
        "device_type", "browser", "marketing_channel", "product_id",
        "category", "price", "quantity"
    ]
    
    with open(csv_file, mode="w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for event in events:
            writer.writerow(event)
            
    print(f"Generated {len(events)} events for {num_sessions} sessions.")
    print(f"Raw data saved to {csv_file}")

if __name__ == "__main__":
    generate_ecommerce_data()
