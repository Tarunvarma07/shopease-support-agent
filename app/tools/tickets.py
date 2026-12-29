from sqlalchemy.orm import Session

from app.database import Customer, Ticket
from app.services.notifications import send_escalation_email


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


def escalate_to_human(
    session: Session, customer_id: int, summary: str, conversation: str
) -> dict:
    """Save an escalation ticket first, then email the support team."""
    ticket = create_support_ticket(session, customer_id, "escalation", summary)
    customer = session.get(Customer, customer_id)
    # The ticket is already saved, so nothing is lost if the email fails
    send_escalation_email(ticket["ticket_id"], customer.email, summary, conversation)
    return ticket
