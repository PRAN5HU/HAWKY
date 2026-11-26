import os
import random
import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta
from pathlib import Path
import sys, os
# Ensure the project root is on the import path so that config modules can be imported when the script is run as a module
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if project_root not in sys.path:
    sys.path.append(project_root)

# Import constants and settings using absolute imports from the project package
from config.constants import CHANNELS, RETURN_TYPES, PRODUCT_CATEGORIES, COLOURS, PAYMENT_METHODS, CUSTOMER_TYPES
from config.settings import RAW_DATA_DIR, RANDOM_SEED

fake = Faker()
random.seed(RANDOM_SEED)
np.random.seed(RANDOM_SEED)
Faker.seed(RANDOM_SEED)

def generate_products(num_skus: int = 20) -> pd.DataFrame:
    """Generate a products dataframe with deterministic SKUs and attributes."""
    skus = []
    rows = []
    base_names = ["Commuter 28L", "Voyager 40L", "Kids School Bag", "Everyday Laptop Backpack"]
    for i in range(num_skus):
        product_name = random.choice(base_names)
        sku = f"SKU{i:04d}"
        category = random.choice(PRODUCT_CATEGORIES)
        colour = random.choice(COLOURS)
        capacity = random.choice([28, 30, 35, 40])
        official_laptop_limit = random.choice([15.6, 16.0])
        product_version = random.choice(["v1", "v2"])
        manufacturing_vendor = random.choice(["VendorA", "VendorB", "VendorC"])
        product_cost = round(random.uniform(1500, 3000), 2)
        selling_price = round(product_cost * random.uniform(1.3, 1.6), 2)
        description = f"{product_name} in {colour} with {capacity}L capacity."
        rows.append({
            "sku": sku,
            "product_name": product_name,
            "category": category,
            "colour": colour,
            "capacity_litres": capacity,
            "official_laptop_limit": official_laptop_limit,
            "product_version": product_version,
            "manufacturing_vendor": manufacturing_vendor,
            "product_cost": product_cost,
            "selling_price": selling_price,
            "product_description": description,
        })
        skus.append(sku)
    return pd.DataFrame(rows)

def generate_customers(num_customers: int = 1500) -> pd.DataFrame:
    rows = []
    for i in range(num_customers):
        customer_id = f"CUST{i:05d}"
        segment = random.choice(["Urban", "Suburban", "Rural"])
        first_order = fake.date_between(start_date="-2y", end_date="-1y")
        total_orders = random.randint(1, 10)
        lifetime_revenue = round(random.uniform(2000, 50000), 2)
        cust_type = random.choice(CUSTOMER_TYPES)
        city = fake.city()
        acquisition_channel = random.choice(CHANNELS)
        rows.append({
            "customer_id": customer_id,
            "customer_segment": segment,
            "first_order_date": first_order,
            "total_orders": total_orders,
            "lifetime_revenue": lifetime_revenue,
            "customer_type": cust_type,
            "city": city,
            "acquisition_channel": acquisition_channel,
        })
    return pd.DataFrame(rows)

def generate_orders(num_orders: int = 5000, products_df: pd.DataFrame = None, customers_df: pd.DataFrame = None) -> pd.DataFrame:
    if products_df is None:
        products_df = generate_products()
    if customers_df is None:
        customers_df = generate_customers()
    rows = []
    for i in range(num_orders):
        order_id = f"ORD{i:07d}"
        order_date = fake.date_between(start_date="-1y", end_date="today")
        customer = customers_df.sample(1, random_state=RANDOM_SEED + i).iloc[0]
        sku_row = products_df.sample(1, random_state=RANDOM_SEED + i + 1000).iloc[0]
        quantity = random.choice([1, 2])
        selling_price = sku_row["selling_price"] * quantity
        discount = round(selling_price * random.choice([0, 0.05, 0.10, 0.15]), 2)
        net_revenue = selling_price - discount
        channel = random.choices(CHANNELS, weights=[0.55, 0.25, 0.12, 0.08])[0]
        payment_method = random.choice(PAYMENT_METHODS)
        customer_type = customer["customer_type"]
        campaign_id = f"CAMP{random.randint(1,40):04d}" if random.random() < 0.9 else None
        creative_id = f"CRTV{random.randint(1,80):04d}" if campaign_id else None
        influencer_code = f"INF{random.randint(1,20):03d}" if random.random() < 0.2 else None
        utm_source = random.choice(["meta", "google", "email", "referral"])
        utm_medium = random.choice(["cpc", "social", "email"])
        utm_campaign = campaign_id if campaign_id else "organic"
        delivery_status = random.choices(["Delivered", "In Transit", "Failed"], weights=[0.88, 0.08, 0.04])[0]
        delivery_date = (order_date + timedelta(days=random.randint(2,7))) if delivery_status == "Delivered" else None
        order_status = "Cancelled" if random.random() < 0.035 else "Completed"
        rows.append({
            "order_id": order_id,
            "order_date": order_date,
            "customer_id": customer["customer_id"],
            "sku": sku_row["sku"],
            "product_name": sku_row["product_name"],
            "product_category": sku_row["category"],
            "colour": sku_row["colour"],
            "quantity": quantity,
            "selling_price": selling_price,
            "discount": discount,
            "net_revenue": net_revenue,
            "channel": channel,
            "payment_method": payment_method,
            "customer_type": customer_type,
            "campaign_id": campaign_id,
            "creative_id": creative_id,
            "influencer_code": influencer_code,
            "utm_source": utm_source,
            "utm_medium": utm_medium,
            "utm_campaign": utm_campaign,
            "delivery_status": delivery_status,
            "delivery_date": delivery_date,
            "order_status": order_status,
        })
    return pd.DataFrame(rows)

def generate_returns(orders_df: pd.DataFrame, return_rate: float = 0.20) -> pd.DataFrame:
    # Aim for approx 20% of orders resulting in some return/RTO/exchange record
    # Only mature outcomes are sampled: delivered orders can be returned or
    # exchanged; failed deliveries can become RTOs. In-transit orders stay open.
    eligible = orders_df[(orders_df["order_status"] == "Completed") & orders_df["delivery_status"].isin(["Delivered", "Failed"])].copy()
    num_returns = int(len(eligible) * return_rate)
    sampled = eligible.sample(num_returns, random_state=RANDOM_SEED)
    rows = []
    for idx, order in sampled.iterrows():
        return_id = f"RET{idx:07d}"
        return_date = order["delivery_date"] + timedelta(days=random.randint(1, 14)) if pd.notnull(order["delivery_date"]) else order["order_date"] + timedelta(days=7)
        # Order/customer patterns create understandable return clusters.
        return_type = "RTO" if order["delivery_status"] == "Failed" else random.choices(["Customer Return", "Exchange"], weights=[0.91, 0.09])[0]
        if order["product_name"] == "Commuter 28L":
            reason_raw = random.choices(["Laptop does not fit", "Bag smaller than expected", "Colour looks different", "Product looks different from ad", "Did not like the product", "Damaged in transit"], weights=[.28,.22,.16,.12,.17,.05])[0]
        else:
            reason_raw = random.choice([
            "Laptop does not fit",
            "Bag smaller than expected",
            "Colour looks different",
            "Zip difficult to close",
            "Product looks different from ad",
            "Did not like the product",
            "Damaged in transit",
            "Wrong item shipped",
            "Other"
        ])
        # Simple rule‑based category mapping
        mapping = {
            "Laptop does not fit": "Laptop compatibility",
            "Bag smaller than expected": "Size expectation mismatch",
            "Colour looks different": "Colour mismatch",
            "Zip difficult to close": "Product quality",
            "Product looks different from ad": "Not as described",
            "Did not like the product": "Other",
            "Damaged in transit": "Damaged in transit",
            "Wrong item shipped": "Wrong item",
        }
        reason_category = mapping.get(reason_raw, "Generic preference")
        qc_grade = random.choices(["A", "B", "C"], weights=[0.78, 0.15, 0.07])[0]
        reverse_pickup_cost = round(random.uniform(140, 180), 2)
        qc_cost = round(random.uniform(30, 60), 2)
        repacking_cost = round(random.uniform(20, 40), 2)
        inventory_loss = round(random.uniform(0, 200), 2) if random.random() < 0.12 else 0.0
        resale_status = random.choice(["Seconds Sale", "Unsellable", "Return to Vendor"])
        refund_amount = order["net_revenue"]
        return_status = random.choice(["Processed", "Pending", "Rejected"])
        rows.append({
            "return_id": return_id,
            "order_id": order["order_id"],
            "return_date": return_date,
            "return_type": return_type,
            "return_reason_raw": reason_raw,
            "return_reason_category": reason_category,
            "customer_comment": reason_raw,
            "qc_grade": qc_grade,
            "reverse_pickup_cost": reverse_pickup_cost,
            "qc_cost": qc_cost,
            "repacking_cost": repacking_cost,
            "inventory_loss": inventory_loss,
            "resale_status": resale_status,
            "refund_amount": refund_amount,
            "return_status": return_status,
        })
    return pd.DataFrame(rows)

def generate_campaigns(num_campaigns: int = 40) -> pd.DataFrame:
    rows = []
    for i in range(1, num_campaigns + 1):
        campaign_id = f"CAMP{i:04d}"
        name = f"{random.choice(['Spring', 'Summer', 'Festive', 'Clearance'])} {random.choice(['Launch', 'Sale', 'Push'])} {i}"
        platform = random.choice(['Meta', 'Google', 'Influencer'])
        product_name = random.choice(['Commuter 28L', 'Voyager 40L', 'Kids School Bag', 'Everyday Laptop Backpack'])
        creative_id = f"CRTV{random.randint(1,80):04d}"
        campaign_type = random.choice(['Brand Awareness', 'Performance'])
        spend = round(random.uniform(20000, 200000), 2)
        impressions = random.randint(100000, 2000000)
        clicks = random.randint(5000, 50000)
        reported_purchases = random.randint(200, 2000)
        reported_revenue = reported_purchases * random.uniform(3000, 9000)
        reported_roas = reported_revenue / spend if spend else 0
        start_date = fake.date_between(start_date="-1y", end_date="-6m")
        end_date = start_date + timedelta(days=random.randint(30, 90))
        rows.append({
            "campaign_id": campaign_id,
            "campaign_name": name,
            "platform": platform,
            "product_name": product_name,
            "creative_id": creative_id,
            "campaign_type": campaign_type,
            "spend": spend,
            "impressions": impressions,
            "clicks": clicks,
            "reported_purchases": reported_purchases,
            "reported_revenue": reported_revenue,
            "reported_roas": reported_roas,
            "start_date": start_date,
            "end_date": end_date,
        })
    return pd.DataFrame(rows)

def generate_support_tickets(orders_df: pd.DataFrame, customers_df: pd.DataFrame, num_tickets: int = 600) -> pd.DataFrame:
    rows = []
    for i in range(num_tickets):
        ticket_id = f"TCK{i:06d}"
        order = orders_df.sample(1, random_state=RANDOM_SEED + i).iloc[0]
        ticket_date = order["order_date"] + timedelta(days=random.randint(0, 30))
        channel = random.choice(["Email", "WhatsApp", "Live Chat", "Phone"])
        message = random.choice([
            "My laptop does not fit properly.",
            "The bag is smaller than expected.",
            "The colour looks different.",
            "The zip is difficult to close.",
            "The product looks different from the advertisement.",
        ])
        issue_category = random.choice(["Fit", "Size", "Colour", "Quality", "Description Mismatch"])
        sentiment = random.choice(["Negative", "Neutral", "Positive"])
        resolution_status = random.choice(["Resolved", "Pending", "Escalated"])
        rows.append({
            "ticket_id": ticket_id,
            "order_id": order["order_id"],
            "customer_id": order["customer_id"],
            "ticket_date": ticket_date,
            "ticket_channel": channel,
            "customer_message": message,
            "issue_category": issue_category,
            "sentiment": sentiment,
            "resolution_status": resolution_status,
        })
    return pd.DataFrame(rows)

def generate_creatives(campaigns_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for idx, camp in campaigns_df.iterrows():
        # One creative per campaign for simplicity
        creative_id = camp["creative_id"]
        creator_name = f"Creator{random.randint(1,30)}"
        creative_name = f"{camp['campaign_name']} Creative"
        creative_type = random.choice(['Image', 'Video', 'Carousel'])
        advertised_product = camp["product_name"]
        advertised_capacity = random.choice([28, 30, 35, 40])
        advertised_laptop_limit = random.choice([15.6, 16.0])
        actual_laptop_limit = 15.6 if advertised_laptop_limit == 16.0 else 15.6
        colour_representation = random.choice(COLOURS)
        claims_description = f"Supports {advertised_laptop_limit}" if advertised_laptop_limit == 16.0 else f"Supports laptops up to {advertised_laptop_limit}" 
        approval_status = random.choice(["Approved", "Pending", "Rejected"])
        rows.append({
            "creative_id": creative_id,
            "campaign_id": camp["campaign_id"],
            "creator_name": creator_name,
            "creative_name": creative_name,
            "creative_type": creative_type,
            "advertised_product": advertised_product,
            "advertised_capacity": advertised_capacity,
            "advertised_laptop_limit": advertised_laptop_limit,
            "actual_laptop_limit": actual_laptop_limit,
            "colour_representation": colour_representation,
            "claims_description": claims_description,
            "approval_status": approval_status,
        })
    return pd.DataFrame(rows)

def save_dataframe(df: pd.DataFrame, filename: str):
    path = RAW_DATA_DIR / filename
    df.to_csv(path, index=False)

def main():
    # Generate base tables
    products = generate_products()
    customers = generate_customers()
    orders = generate_orders(products_df=products, customers_df=customers)
    returns = generate_returns(orders)
    campaigns = generate_campaigns()
    creatives = generate_creatives(campaigns)
    tickets = generate_support_tickets(orders, customers)

    # Save all CSVs
    save_dataframe(products, "products.csv")
    save_dataframe(customers, "customers.csv")
    save_dataframe(orders, "orders.csv")
    save_dataframe(returns, "returns.csv")
    save_dataframe(campaigns, "campaigns.csv")
    save_dataframe(creatives, "creative_claims.csv")
    save_dataframe(tickets, "support_tickets.csv")
    print("All synthetic datasets generated under", RAW_DATA_DIR)

if __name__ == "__main__":
    main()
