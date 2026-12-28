from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base, Customer, Order, Ticket
from app.tools.orders import check_return_eligibility, get_order_status, list_my_orders
from app.tools.tickets import create_support_ticket


@pytest.fixture
def session():
    # A temporary database in memory, so tests never touch shopease
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                Customer(id=1, name="Ravi", email="ravi@example.com"),
                Customer(id=2, name="Priya", email="priya@example.com"),
            ]
        )
        session.flush()
        session.add(
            Order(
                order_number="ORD-1",
                customer_id=1,
                product_name="Backpack",
                total=1299,
                status="shipped",
            )
        )
        session.commit()
        yield session


def test_customer_can_see_own_order(session):
    result = get_order_status(session, customer_id=1, order_number="ORD-1")
    assert result["found"] is True
    assert result["status"] == "shipped"


def test_customer_cannot_see_another_customers_order(session):
    result = get_order_status(session, customer_id=2, order_number="ORD-1")
    assert result == {"found": False, "message": "Order not found"}


def test_unknown_order_is_not_found(session):
    result = get_order_status(session, customer_id=1, order_number="ORD-999")
    assert result["found"] is False


@pytest.mark.parametrize(
    "status, days_ago, is_returnable, expected",
    [
        ("delivered", 7, True, True),  # last day of the return period
        ("delivered", 8, True, False),  # one day too late
        ("delivered", 2, False, False),  # product cannot be returned
        ("shipped", None, True, False),  # not delivered yet
    ],
)
def test_return_eligibility(session, status, days_ago, is_returnable, expected):
    delivered_at = None if days_ago is None else date.today() - timedelta(days=days_ago)
    session.add(
        Order(
            order_number="ORD-2",
            customer_id=1,
            product_name="Running Shoes",
            total=2499,
            status=status,
            delivered_at=delivered_at,
            is_returnable=is_returnable,
        )
    )
    session.commit()

    result = check_return_eligibility(session, customer_id=1, order_number="ORD-2")
    assert result["eligible"] is expected


def test_cannot_check_return_for_another_customers_order(session):
    result = check_return_eligibility(session, customer_id=2, order_number="ORD-1")
    assert result == {"eligible": False, "reason": "Order not found"}


def test_create_support_ticket(session):
    result = create_support_ticket(
        session,
        customer_id=1,
        category="damaged_product",
        description="My backpack arrived torn",
    )

    ticket = session.get(Ticket, result["ticket_id"])
    assert ticket.customer_id == 1
    assert ticket.description == "My backpack arrived torn"
    assert ticket.status == "open"


def test_list_my_orders_shows_only_own_orders(session):
    session.add(
        Order(
            order_number="ORD-2",
            customer_id=2,
            product_name="Smart Watch",
            total=3999,
            status="pending",
        )
    )
    session.commit()

    orders = list_my_orders(session, customer_id=1)
    assert [order["order_number"] for order in orders] == ["ORD-1"]


def test_list_my_orders_is_empty_without_orders(session):
    assert list_my_orders(session, customer_id=2) == []
