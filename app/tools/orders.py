from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Order

RETURN_WINDOW_DAYS = 7


def find_order(session: Session, customer_id: int, order_number: str) -> Order | None:
    """Find an order, only if it belongs to this customer."""
    return session.scalar(
        select(Order).where(
            Order.order_number == order_number,
            Order.customer_id == customer_id,
        )
    )


def get_order_status(session: Session, customer_id: int, order_number: str) -> dict:
    """Return the status of an order."""
    order = find_order(session, customer_id, order_number)

    if order is None:
        return {"found": False, "message": "Order not found"}

    return {
        "found": True,
        "order_number": order.order_number,
        "product_name": order.product_name,
        "status": order.status,
        "expected_delivery": order.expected_delivery,
        "delivered_at": order.delivered_at,
    }


def check_return_eligibility(session: Session, customer_id: int, order_number: str) -> dict:
    """Check if an order can be returned, and give the reason."""
    order = find_order(session, customer_id, order_number)

    if order is None:
        return {"eligible": False, "reason": "Order not found"}

    if order.status != "delivered" or order.delivered_at is None:
        return {"eligible": False, "reason": "Order has not been delivered"}

    if not order.is_returnable:
        return {"eligible": False, "reason": "This product cannot be returned"}

    days_since_delivery = (date.today() - order.delivered_at).days
    if days_since_delivery > RETURN_WINDOW_DAYS:
        return {"eligible": False, "reason": f"The {RETURN_WINDOW_DAYS}-day return period has ended"}

    return {"eligible": True, "reason": f"Order is within the {RETURN_WINDOW_DAYS}-day return period"}


def list_my_orders(session: Session, customer_id: int) -> list[dict]:
    """Return all orders that belong to this customer, newest first."""
    orders = session.scalars(
        select(Order).where(Order.customer_id == customer_id).order_by(Order.id.desc())
    )
    return [
        {
            "order_number": order.order_number,
            "product_name": order.product_name,
            "status": order.status,
        }
        for order in orders
    ]
