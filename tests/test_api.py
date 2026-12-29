from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import chat
from app.api.auth import create_token
from app.database import Base, Customer
from app.main import app

client = TestClient(app)


@pytest.fixture
def agent_calls(monkeypatch):
    """Use a temporary database and a fake agent. Return what the agent was sent."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)
    with TestSession() as session:
        session.add_all(
            [
                Customer(id=1, name="Ravi", email="ravi@example.com"),
                Customer(id=5, name="Priya", email="priya@example.com"),
            ]
        )
        session.commit()

    calls = []

    def fake_agent(customer_id, messages):
        calls.append(messages)
        return [SimpleNamespace(text=f"Hello customer {customer_id}")]

    monkeypatch.setattr(chat, "SessionLocal", TestSession)
    monkeypatch.setattr(chat, "run_agent", fake_agent)
    return calls


def send(customer_id, message, conversation_id=None):
    return client.post(
        "/api/v1/chat",
        json={"message": message, "conversation_id": conversation_id},
        headers={"Authorization": f"Bearer {create_token(customer_id)}"},
    )


def test_chat_uses_the_customer_from_the_token(agent_calls):
    response = send(5, "Hi")
    assert response.status_code == 200
    assert response.json()["reply"] == "Hello customer 5"


def test_chat_rejects_a_fake_token():
    response = client.post(
        "/api/v1/chat",
        json={"message": "Hi"},
        headers={"Authorization": "Bearer fake-token"},
    )
    assert response.status_code == 401


def test_chat_remembers_earlier_messages(agent_calls):
    conversation_id = send(5, "Where is my order?").json()["conversation_id"]
    send(5, "The second one", conversation_id)

    assert agent_calls[1] == [
        {"role": "user", "content": "Where is my order?"},
        {"role": "assistant", "content": "Hello customer 5"},
        {"role": "user", "content": "The second one"},
    ]


def test_customer_cannot_use_another_customers_conversation(agent_calls):
    conversation_id = send(5, "Where is my order?").json()["conversation_id"]
    response = send(1, "Show me this chat", conversation_id)

    assert response.status_code == 404
    assert len(agent_calls) == 1  # the agent never saw the other customer's chat
