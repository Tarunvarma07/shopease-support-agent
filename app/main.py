import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.api.chat import router as chat_router

logger = logging.getLogger(__name__)

app = FastAPI(
    title="ShopEase Support AI Agent",
    description="Backend API for an AI-powered customer support agent",
    version="0.1.0",
)
app.include_router(chat_router)


@app.exception_handler(SQLAlchemyError)
def database_error(request: Request, error: SQLAlchemyError) -> JSONResponse:
    """Log the real error, but do not show database details to the customer."""
    logger.error("The database failed", exc_info=error)
    return JSONResponse(
        status_code=503, content={"detail": "The service is unavailable. Try again later."}
    )


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "customer-support-agent",
    }
