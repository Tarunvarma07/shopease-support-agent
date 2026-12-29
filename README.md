# ShopEase Support AI Agent

A backend AI support agent for ShopEase, a fictional e-commerce store.

## Run (PowerShell)

First create a PostgreSQL database named `shopease` and a `.env` file with
`DATABASE_URL`, `GOOGLE_API_KEY` and `SECRET_KEY`.

To get escalation emails, also add `SMTP_EMAIL`, `SMTP_PASSWORD` (a Gmail app password)
and `SUPPORT_EMAIL` (the inbox that receives them).

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m app.database
.venv\Scripts\python -m scripts.load_seed_data
.venv\Scripts\python -m scripts.ingest_knowledge_base
.venv\Scripts\python -m uvicorn app.main:app --reload
```

- Health check: http://127.0.0.1:8000/health
- API docs: http://127.0.0.1:8000/docs
