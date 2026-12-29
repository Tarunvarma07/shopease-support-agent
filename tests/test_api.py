from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api import chat
from app.api.auth import SECRET_KEY, create_token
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


def make_token(key, days):
    expires = datetime.now(timezone.utc) + timedelta(days=days)
    return jwt.encode({"sub": "5", "exp": expires}, key, algorithm="HS256")


@pytest.mark.parametrize(
    "headers",
    [
        {},  # no token
        {"Authorization": "Bearer fake-token"},
        {"Authorization": f"Bearer {make_token(SECRET_KEY, days=-1)}"},  # expired
        {"Authorization": f"Bearer {make_token('an-attackers-own-secret-key-123456', days=1)}"},
    ],
    ids=["missing", "fake", "expired", "wrong key"],
)
def test_chat_rejects_bad_tokens(agent_calls, headers):
    response = client.post("/api/v1/chat", json={"message": "Hi"}, headers=headers)
    assert response.status_code == 401
    assert agent_calls == []  # the agent never ran


@pytest.mark.parametrize("message", ["", "   ", "a" * 2001], ids=["empty", "spaces", "too long"])
def test_chat_rejects_bad_messages(agent_calls, message):
    assert send(5, message).status_code == 422
    assert agent_calls == []


def test_ai_failure_gives_a_clear_error(agent_calls, monkeypatch):
    def broken_agent(*args):
        raise RuntimeError("secret AI details")

    monkeypatch.setattr(chat, "run_agent", broken_agent)
    response = send(5, "Hi")
    assert response.status_code == 503
    assert "secret" not in response.text


@pytest.mark.parametrize("conversation_id", [None, 1], ids=["saving", "loading"])
def test_database_failure_gives_a_clear_error(agent_calls, monkeypatch, conversation_id):
    def broken_database():
        raise OperationalError("SELECT 1", {}, Exception("secret database details"))

    monkeypatch.setattr(chat, "SessionLocal", broken_database)
    response = send(5, "Hi", conversation_id)
    assert response.status_code == 503
    assert "secret" not in response.text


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
