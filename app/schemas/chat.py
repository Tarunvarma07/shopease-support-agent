from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    # The example that Swagger shows, without a conversation_id
    model_config = {"json_schema_extra": {"example": {"message": "What orders do I have?"}}}

    message: str = Field(min_length=1, max_length=2000)
    conversation_id: int | None = None  # leave empty to start a new conversation


class ChatResponse(BaseModel):
    reply: str
    conversation_id: int  # send this back with the next message
