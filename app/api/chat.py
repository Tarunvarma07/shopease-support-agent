import logging

from fastapi import APIRouter, Depends, HTTPException

from app.agents.support_agent import run_agent
from app.api.auth import get_customer_id
from app.database import SessionLocal
from app.schemas.chat import ChatRequest, ChatResponse
from app.services import conversations

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1")


@router.post("/chat")
def chat(request: ChatRequest, customer_id: int = Depends(get_customer_id)) -> ChatResponse:
    history = []
    if request.conversation_id is not None:
        with SessionLocal() as session:
            if not conversations.find_conversation(session, customer_id, request.conversation_id):
                raise HTTPException(status_code=404, detail="Conversation not found")
            history = conversations.load_messages(session, request.conversation_id)

    try:
        messages = run_agent(customer_id, [*history, {"role": "user", "content": request.message}])
    except Exception:
        logger.exception("The agent failed")
        raise HTTPException(status_code=503, detail="The assistant is unavailable. Try again later.")

    reply = messages[-1].text
    with SessionLocal() as session:
        conversation_id = conversations.save_messages(
            session, customer_id, request.conversation_id, request.message, reply
        )
    return ChatResponse(reply=reply, conversation_id=conversation_id)
