# ShopEase Support AI Agent

[![Tests](https://github.com/Tarunvarma07/shopease-support-agent/actions/workflows/tests.yaml/badge.svg)](https://github.com/Tarunvarma07/shopease-support-agent/actions/workflows/tests.yaml)

A backend AI agent that answers customer questions for ShopEase, a fictional online store.
It looks up real order data, follows the store's rules, and hands over to a human when needed.

| Customer asks | What the agent does |
|---|---|
| "Where is my order?" | Reads the order from PostgreSQL |
| "Can I return ORD-1022?" | Checks the 7-day return rule in code |
| "How long do refunds take?" | Searches the store policies (RAG) |
| "My earbuds arrived broken" | Saves a support ticket |
| "I want to talk to a human" | Asks why, saves a ticket and emails the support team |

## How it works

```mermaid
flowchart LR
    C[Customer] --> API[FastAPI /chat]
    API --> T[Check token]
    T --> A[LangGraph agent + Gemini]
    A --> O[Order, return and ticket tools]
    A --> K[Policy search]
    O --> DB[(PostgreSQL)]
    K --> Q[(Qdrant)]
    O --> E[Email to support]
```

The customer ID comes from the signed token, never from the AI. So even a tricked AI cannot
read another customer's orders. More details: [architecture](docs/architecture.md) and
[data](docs/data_pipeline.md).

**Built with:** Python, FastAPI, LangGraph, Gemini, PostgreSQL, Qdrant, Docker, GitHub Actions

## Run with Docker

You need Docker Desktop and a [Gemini API key](https://aistudio.google.com/apikey).

1. Create a file named `.env` in this folder:

   ```
   GOOGLE_API_KEY=your_gemini_key
   SECRET_KEY=any_long_random_text_with_32_or_more_characters
   ```

   To get escalation emails, also add `SMTP_EMAIL`, `SMTP_PASSWORD` (a Gmail app password) and
   `SUPPORT_EMAIL` (the inbox that receives them). Without them, tickets are still saved.

2. Start the API and its database:

   ```
   docker compose up -d --build
   ```

3. The first time, prepare the policy search:

   ```
   docker compose exec api python -m scripts.ingest_knowledge_base
   ```

To stop everything, run `docker compose down`.

## Try it

1. Create a demo token for customer 5:

   ```
   docker compose exec api python -m app.api.auth 5
   ```

2. Open http://127.0.0.1:8001/docs, click **Authorize** and paste the token.

3. Send this to `POST /api/v1/chat`:

   ```json
   { "message": "What orders do I have?" }
   ```

4. The reply has a `conversation_id`. Send it back and the agent remembers the chat:

   ```json
   { "message": "When will the shipped one arrive?", "conversation_id": 1 }
   ```

| Code | Meaning |
|---|---|
| 401 | The token is missing, fake or expired |
| 404 | The conversation does not exist or belongs to another customer |
| 422 | The message is empty or longer than 2,000 characters |
| 503 | Gemini or the database is unavailable |

## Tests and evaluation

- **33 automated tests** use a fake AI and a temporary database, and run on every push:
  `python -m pytest`
- **30 evaluation questions** check that the real agent chooses the right tool:
  `python -m scripts.evaluate_agent`

The first full evaluation scored 28 / 30. After fixing how unclear complaints were handled, it
scored 30 / 30. This is a small set and checks only the tool, not every word of the reply.

## Run without Docker (Windows)

Create a PostgreSQL database named `shopease`, and add this line to `.env`:

```
DATABASE_URL=postgresql+psycopg://postgres:your_password@localhost:5432/shopease
```

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m app.database
.venv\Scripts\python -m scripts.load_seed_data
.venv\Scripts\python -m scripts.ingest_knowledge_base
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs.

## Known limits

- The store, customers and policies are made up.
- Demo tokens are created by a command, because there is no login page.
- The AI can behave differently each time, so it sometimes escalates without asking why first.

The problems found while building this, and how they were solved, are in the
[project journey](docs/project_journey.md).
