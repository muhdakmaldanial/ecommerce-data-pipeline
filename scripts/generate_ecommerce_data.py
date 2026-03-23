"""
Generate synthetic e-commerce data for the pipeline.
Uses Faker with a fixed seed for reproducibility.

Generates:
    - customers.csv   (~5,000 records)
    - products.csv    (~500 records)
    - orders.csv      (~50,000 records)
    - payments.csv    (~55,000 records — some orders have split payments)
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

from faker import Faker

# Fixed seed for reproducibility
SEED = 42
random.seed(SEED)
fake = Faker()
Faker.seed(SEED)

OUTPUT_DIR = Path(__file__).parent.parent / "data" / "generated"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# --- Configuration ---
NUM_CUSTOMERS = 5_000
NUM_PRODUCTS = 500
NUM_ORDERS = 50_000
DATE_START = datetime(2023, 1, 1)
DATE_END = datetime(2024, 12, 31)

SEGMENTS = ["consumer", "business", "enterprise"]
COUNTRIES = ["US", "GB", "DE", "MY", "SG", "AU", "CA", "IN", "JP", "FR"]
ORDER_STATUSES = ["pending", "confirmed", "shipped", "delivered", "cancelled", "refunded"]
ORDER_CHANNELS = ["web", "mobile_app", "marketplace", "phone", "in_store"]
PAYMENT_METHODS = ["credit_card", "debit_card", "paypal", "bank_transfer", "crypto"]
PAYMENT_STATUSES = ["completed", "pending", "failed", "refunded"]

CATEGORIES = {
    "Electronics": ["Laptops", "Phones", "Tablets", "Headphones", "Cameras"],
    "Clothing": ["Shirts", "Pants", "Shoes", "Jackets", "Accessories"],
    "Home": ["Furniture", "Kitchen", "Bedding", "Lighting", "Decor"],
    "Sports": ["Fitness", "Outdoor", "Cycling", "Swimming", "Running"],
    "Books": ["Fiction", "Non-Fiction", "Technical", "Children", "Comics"],
}


def random_date(start: datetime, end: datetime) -> str:
    delta = end - start
    offset = random.randint(0, delta.days)
    return (start + timedelta(days=offset)).strftime("%Y-%m-%d")


def generate_customers():
    print(f"Generating {NUM_CUSTOMERS} customers...")
    rows = []
    for i in range(1, NUM_CUSTOMERS + 1):
        rows.append({
            "customer_id": f"CUST-{i:06d}",
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.unique.email(),
            "country_code": random.choice(COUNTRIES),
            "segment": random.choices(SEGMENTS, weights=[60, 30, 10])[0],
            "created_at": random_date(
                datetime(2020, 1, 1), DATE_END
            ),
        })

    path = OUTPUT_DIR / "customers.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"  Written to {path} ({len(rows)} rows)")
    return [r["customer_id"] for r in rows]


def generate_products():
    print(f"Generating {NUM_PRODUCTS} products...")
    rows = []
    for i in range(1, NUM_PRODUCTS + 1):
        category = random.choice(list(CATEGORIES.keys()))
        subcategory = random.choice(CATEGORIES[category])
        rows.append({
            "product_id": f"PROD-{i:05d}",
            "product_name": f"{fake.word().title()} {subcategory} {fake.word().title()}",
            "category": category,
            "subcategory": subcategory,
            "unit_price": round(random.uniform(5.0, 500.0), 2),
            "cost_price": round(random.uniform(2.0, 300.0), 2),
            "supplier": fake.company(),
            "is_active": random.choices([True, False], weights=[90, 10])[0],
        })

    path = OUTPUT_DIR / "products.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"  Written to {path} ({len(rows)} rows)")
    return [r["product_id"] for r in rows]


def generate_orders(customer_ids: list, product_ids: list):
    print(f"Generating {NUM_ORDERS} orders...")
    rows = []
    for i in range(1, NUM_ORDERS + 1):
        order_date = random_date(DATE_START, DATE_END)
        status = random.choices(
            ORDER_STATUSES,
            weights=[5, 10, 15, 55, 10, 5],
        )[0]

        # Shipped date only if status is shipped/delivered
        shipped_date = ""
        if status in ("shipped", "delivered"):
            base = datetime.strptime(order_date, "%Y-%m-%d")
            shipped_date = (base + timedelta(days=random.randint(1, 14))).strftime("%Y-%m-%d")

        product_id = random.choice(product_ids)
        quantity = random.choices(
            range(1, 21),
            weights=[40] + [5] * 4 + [3] * 5 + [1] * 10,
        )[0]

        rows.append({
            "order_id": f"ORD-{i:07d}",
            "customer_id": random.choice(customer_ids),
            "product_id": product_id,
            "quantity": quantity,
            "unit_price": round(random.uniform(5.0, 500.0), 2),
            "discount_pct": random.choices(
                [0, 5, 10, 15, 20, 25],
                weights=[50, 15, 15, 10, 7, 3],
            )[0],
            "order_status": status,
            "order_channel": random.choice(ORDER_CHANNELS),
            "order_date": order_date,
            "shipped_date": shipped_date,
        })

    path = OUTPUT_DIR / "orders.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"  Written to {path} ({len(rows)} rows)")
    return [(r["order_id"], r["unit_price"], r["quantity"]) for r in rows]


def generate_payments(order_info: list):
    print("Generating payments...")
    rows = []
    payment_id = 0

    for order_id, unit_price, quantity in order_info:
        total = round(float(unit_price) * int(quantity), 2)

        # 10% of orders have split payments
        num_payments = random.choices([1, 2, 3], weights=[90, 8, 2])[0]

        for j in range(num_payments):
            payment_id += 1
            if num_payments == 1:
                amount = total
            else:
                amount = round(total / num_payments, 2)

            rows.append({
                "payment_id": f"PAY-{payment_id:08d}",
                "order_id": order_id,
                "payment_amount": amount,
                "payment_method": random.choice(PAYMENT_METHODS),
                "payment_status": random.choices(
                    PAYMENT_STATUSES,
                    weights=[80, 10, 7, 3],
                )[0],
                "payment_date": random_date(DATE_START, DATE_END),
            })

    path = OUTPUT_DIR / "payments.csv"
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"  Written to {path} ({len(rows)} rows)")


def main():
    print("=" * 60)
    print("E-Commerce Synthetic Data Generator")
    print(f"Seed: {SEED} | Date Range: {DATE_START.date()} to {DATE_END.date()}")
    print("=" * 60)

    customer_ids = generate_customers()
    product_ids = generate_products()
    order_info = generate_orders(customer_ids, product_ids)
    generate_payments(order_info)

    print("=" * 60)
    print("Done! All files written to:", OUTPUT_DIR)
    print("=" * 60)


if __name__ == "__main__":
    main()
