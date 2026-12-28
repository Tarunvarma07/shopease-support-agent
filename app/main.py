from fastapi import FastAPI

from app.api.chat import router as chat_router

app = FastAPI(
    title="ShopEase Support AI Agent",
    description="Backend API for an AI-powered customer support agent",
    version="0.1.0",
)
app.include_router(chat_router)


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "customer-support-agent",
    }
