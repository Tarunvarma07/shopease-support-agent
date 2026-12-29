import logging
import os
import smtplib
import ssl
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

CONNECTION_ATTEMPTS = 3


def connect_to_gmail() -> smtplib.SMTP_SSL:
    """Connect to Gmail, trying again if the connection stalls."""
    # The SSL context checks that we are really talking to Gmail
    context = ssl.create_default_context()
    for attempt in range(1, CONNECTION_ATTEMPTS + 1):
        try:
            return smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15, context=context)
        except OSError:
            logger.warning("Gmail connection attempt %s failed", attempt)
            if attempt == CONNECTION_ATTEMPTS:
                raise


def send_escalation_email(
    ticket_id: int, customer_email: str, summary: str, conversation: str
) -> bool:
    """Email the support team about an escalation. Return True if it was sent."""
    sender = os.getenv("SMTP_EMAIL")
    password = os.getenv("SMTP_PASSWORD")
    support_email = os.getenv("SUPPORT_EMAIL")

    if not (sender and password and support_email):
        logger.warning("Email settings are missing, so no email was sent")
        return False

    message = EmailMessage()
    message["Subject"] = f"[ShopEase] Escalation - Ticket #{ticket_id}"
    message["From"] = sender
    message["To"] = support_email
    message.set_content(
        f"Customer: {customer_email}\n\n"
        f"What happened:\n{summary}\n\n"
        f"Conversation:\n{conversation}"
    )

    try:
        with connect_to_gmail() as server:
            server.login(sender, password)
            server.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("The escalation email could not be sent")
        return False
    return True
