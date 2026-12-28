from sqlalchemy.orm import Session

from app.database import Ticket


def create_support_ticket(
    session: Session, customer_id: int, category: str, description: str
) -> dict:
    """Save a customer's complaint as a new ticket."""
    ticket = Ticket(customer_id=customer_id, category=category, description=description)
    session.add(ticket)
    session.commit()

    return {
        "ticket_id": ticket.id,
        "category": ticket.category,
        "status": ticket.status,
    }
