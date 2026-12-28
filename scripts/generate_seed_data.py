"""Create made-up customers, orders and tickets as JSON files in data/seed."""

import json
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

SEED_DIR = Path("data/seed")
PRODUCTS = [
    ("Wireless Earbuds", 1499),
    ("Running Shoes", 2499),
    ("Backpack", 1299),
    ("Smart Watch", 3999),
    ("Water Bottle", 499),
]
STATUSES = ["shipped", "delivered", "delivered", "pending", "cancelled"]
TICKETS = [
    ("delivery", "My order is delayed"),
    ("damaged_product", "The product arrived damaged"),
    ("payment", "My payment failed but money was deducted"),
    ("refund", "I have not received my refund"),
    ("other", "I received the wrong item"),
]

# Fixed seeds give the same names and orders every time
random.seed(42)
Faker.seed(42)
fake = Faker("en_IN")
today = date.today()


def create_customers():
    customers = []
    for number in range(1, 11):
        name = f"{fake.first_name()} {fake.last_name()}"
        customers.append({"name": name, "email": f"customer{number}@example.com"})
    return customers


def create_orders(customers):
    orders = []
    for i in range(30):
        product_name, price = random.choice(PRODUCTS)
        status = STATUSES[i % len(STATUSES)]
        expected_delivery = None
        delivered_at = None

        if status in ("pending", "shipped"):
            expected_delivery = today + timedelta(days=random.randint(1, 7))
        elif status == "delivered":
            # Some are recent and some are old, to test the return check later
            delivered_at = today - timedelta(days=random.randint(1, 20))
            expected_delivery = delivered_at

        orders.append(
            {
                "order_number": f"ORD-{1001 + i}",
                "customer_email": random.choice(customers)["email"],
                "product_name": product_name,
                "total": price,
                "status": status,
                "expected_delivery": expected_delivery,
                "delivered_at": delivered_at,
                "is_returnable": product_name != "Water Bottle",
            }
        )
    return orders


def create_tickets(customers):
    return [
        {
            "customer_email": customer["email"],
            "category": category,
            "description": description,
            "status": "open",
        }
        for customer, (category, description) in zip(customers, TICKETS)
    ]


def save(filename, records):
    # default=str turns dates into text such as "2026-01-31"
    text = json.dumps(records, indent=2, default=str)
    (SEED_DIR / filename).write_text(text, encoding="utf-8")
    print(f"{filename}: {len(records)} records")


if __name__ == "__main__":
    SEED_DIR.mkdir(parents=True, exist_ok=True)
    customers = create_customers()
    save("customers.json", customers)
    save("orders.json", create_orders(customers))
    save("tickets.json", create_tickets(customers))
