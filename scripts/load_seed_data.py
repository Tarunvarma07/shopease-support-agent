"""Insert the JSON files from data/seed into the database."""

import json
from datetime import date
from pathlib import Path

from app.database import Customer, Order, SessionLocal, Ticket

SEED_DIR = Path("data/seed")


def read(filename):
    return json.loads((SEED_DIR / filename).read_text(encoding="utf-8"))


def to_date(value):
    return date.fromisoformat(value) if value else None


def load():
    with SessionLocal() as session:
        if session.query(Customer).first():
            print("The database already has data. Nothing was added.")
            return

        customers = [Customer(**row) for row in read("customers.json")]
        session.add_all(customers)
        session.flush()  # sends customers to the database so they get their ids
        customer_ids = {customer.email: customer.id for customer in customers}

        orders = read("orders.json")
        for row in orders:
            row["customer_id"] = customer_ids[row.pop("customer_email")]
            row["expected_delivery"] = to_date(row["expected_delivery"])
            row["delivered_at"] = to_date(row["delivered_at"])
            session.add(Order(**row))

        tickets = read("tickets.json")
        for row in tickets:
            row["customer_id"] = customer_ids[row.pop("customer_email")]
            session.add(Ticket(**row))

        session.commit()
        print(f"Loaded {len(customers)} customers, {len(orders)} orders, {len(tickets)} tickets")


if __name__ == "__main__":
    load()
