from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.api import chat
from app.api.auth import create_token
from app.main import app

client = TestClient(app)


def test_chat_uses_the_customer_from_the_token(monkeypatch):
    # A fake agent, so the test is free and does not call Gemini
    def fake_agent(customer_id, messages):
        return [SimpleNamespace(text=f"Hello customer {customer_id}")]

    monkeypatch.setattr(chat, "run_agent", fake_agent)
    response = client.post(
        "/api/v1/chat",
        json={"message": "Hi"},
        headers={"Authorization": f"Bearer {create_token(5)}"},
    )
    assert response.status_code == 200
    assert response.json() == {"reply": "Hello customer 5"}


def test_chat_rejects_a_fake_token():
    response = client.post(
        "/api/v1/chat",
        json={"message": "Hi"},
        headers={"Authorization": "Bearer fake-token"},
    )
    assert response.status_code == 401
