import logging

from fastapi import APIRouter, Depends, HTTPException

from app.agents.support_agent import run_agent
from app.api.auth import get_customer_id
from app.schemas.chat import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1")


@router.post("/chat")
def chat(request: ChatRequest, customer_id: int = Depends(get_customer_id)) -> ChatResponse:
    try:
        messages = run_agent(customer_id, [{"role": "user", "content": request.message}])
    except Exception:
        logger.exception("The agent failed")
        raise HTTPException(status_code=503, detail="The assistant is unavailable. Try again later.")
    return ChatResponse(reply=messages[-1].text)
