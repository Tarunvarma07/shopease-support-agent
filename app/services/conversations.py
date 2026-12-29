from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import Conversation, Message

# Only recent messages are sent to the AI, so long chats stay fast
MAX_MESSAGES = 20


def find_conversation(
    session: Session, customer_id: int, conversation_id: int
) -> Conversation | None:
    """Find a conversation, only if it belongs to this customer."""
    return session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.customer_id == customer_id,
        )
    )


def load_messages(session: Session, conversation_id: int) -> list[dict]:
    """Return the most recent messages, oldest first."""
    messages = session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id.desc())
        .limit(MAX_MESSAGES)
    ).all()
    return [{"role": message.role, "content": message.content} for message in reversed(messages)]


def save_messages(
    session: Session, customer_id: int, conversation_id: int | None, message: str, reply: str
) -> int:
    """Save the customer's message and the reply. Start a conversation if there is none."""
    if conversation_id is None:
        conversation = Conversation(customer_id=customer_id)
        session.add(conversation)
        session.flush()  # gets the new id from the database
        conversation_id = conversation.id

    session.add(Message(conversation_id=conversation_id, role="user", content=message))
    session.flush()  # keeps the customer's message before the reply
    session.add(Message(conversation_id=conversation_id, role="assistant", content=reply))
    session.commit()
    return conversation_id
