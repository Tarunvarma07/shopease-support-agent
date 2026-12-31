# ShopEase Support AI Agent

[![Tests](https://github.com/Tarunvarma07/shopease-support-agent/actions/workflows/tests.yaml/badge.svg)](https://github.com/Tarunvarma07/shopease-support-agent/actions/workflows/tests.yaml)

An AI agent that handles customer support for an online store. It answers questions using real
order data and store policies, and brings in a human when one is needed.

## Contents

- [The problem](#the-problem)
- [The solution](#the-solution)
- [How it works](#how-it-works)
- [The LangGraph workflow](#the-langgraph-workflow)
- [Features](#features)
- [Tech stack](#tech-stack)
- [Key design decisions](#key-design-decisions)
- [Database schema](#database-schema)
- [Testing](#testing)
- [Setup](#setup)
- [Usage](#usage)
- [Project structure](#project-structure)
- [Current limits](#current-limits)
- [Learn more](#learn-more)

## The problem

Most support questions are simple and repeated: "Where is my order?", "Can I return this?", "How
long do refunds take?" Customers wait in a queue for these answers, while the support team has
less time for the difficult cases.

A plain chatbot does not solve this. It cannot see a customer's orders, and it may invent an
answer, such as promising a return that the store does not allow.

## The solution

This agent understands the question, chooses the right tool, and answers from the result.

| Customer asks | What the agent does |
|---|---|
| "Where is my order?" | Looks up the order in PostgreSQL |
| "Can I return my smart watch?" | Finds the order, then checks the return rules |
| "How long do refunds take?" | Searches the store policies (RAG) |
| "My earbuds arrived broken" | Saves a support ticket |
| "I want to talk to a human" | Asks for the reason, saves a ticket and emails the support team |

It also remembers the conversation, so a customer can ask a follow-up question:

> **Customer:** Can I return my smart watch?<br>
> **Agent:** Yes, your smart watch (order ORD-1018) is eligible for return because it is within the
> 7-day return period!
>
> **Customer:** What about the water bottle?<br>
> **Agent:** The water bottle (order ORD-1007) is not eligible for return.

## How it works

```mermaid
flowchart LR
    C[Customer] --> API[FastAPI]
    API --> A[LangGraph agent + Gemini]
    A --> O[Order and return tools]
    A --> K[Policy search]
    A --> T[Ticket and escalation tools]
    O --> DB[(PostgreSQL)]
    T --> DB
    T --> E[Email to support team]
    K --> Q[(Qdrant)]
```

1. The customer sends a message with a signed token that says who they are.
2. The API loads the earlier messages and passes everything to the agent.
3. Gemini decides which tool is needed, and the code runs it.
4. Gemini reads the result. It uses another tool if needed, or writes the reply.
5. The API saves the message and the reply, then answers the customer.

## The LangGraph workflow

The agent is a small graph with two nodes. It is defined in
[app/agents/support_agent.py](app/agents/support_agent.py).

```mermaid
flowchart LR
    S([Start]) --> A[agent]
    A -->|needs a tool| T[tools]
    T -->|result| A
    A -->|answer is ready| E([End])
```

| Part | What it does |
|---|---|
| `agent` node | Sends the chat and the tool list to Gemini, which asks for a tool or writes the answer |
| `tools` node | Runs the tool Gemini asked for and adds the result to the chat |
| Condition after `agent` | Goes to `tools` if Gemini asked for one, otherwise finishes |

For "Can I return my smart watch?", the agent goes around the loop twice: `list_my_orders` finds the
order number, then `check_return_eligibility` checks the rules. A limit of 12 steps stops the agent
if it keeps calling tools.

## Features

**The agent has 6 tools:**

| Tool | What it does |
|---|---|
| `list_my_orders` | Lists the customer's orders |
| `get_order_status` | Shows the status and delivery dates of one order |
| `check_return_eligibility` | Checks the return rules: delivered, returnable, and within 7 days |
| `search_knowledge_base` | Finds the 3 closest policy sections |
| `create_support_ticket` | Saves a problem for the support team |
| `escalate_to_human` | Saves a ticket and emails the support team with the whole chat |

**The API also provides:**

- **Chat memory:** saves every conversation and sends the last 20 messages to the agent.
- **Token check:** each request must have a valid token, which lasts 7 days.
- **Clear errors:** if Gemini or the database is down, the customer gets a simple message, and the
  real error goes to the log.

The agent cannot cancel orders or give refunds. It offers to create a ticket instead.

## Tech stack

| Tool | Used for |
|---|---|
| Python 3.12 | The programming language |
| FastAPI | The chat API |
| LangGraph | The agent loop and tool calling |
| Gemini | Understanding messages, choosing tools and creating embeddings |
| PostgreSQL and SQLAlchemy | Customers, orders, tickets and chats |
| Qdrant | Searching the store policies by meaning |
| Docker Compose | Running the API and the database together |
| pytest and GitHub Actions | Running the tests on every push |

## Key design decisions

- **The AI chooses the tool, but the code applies the rules.** Whether an order can be returned is
  decided in Python, not by the AI.
- **Customers can see only their own data.** The customer ID comes from the token, and the AI cannot
  change it. Asking for another customer's order gives "not found".
- **Policy answers come from the store's documents.** The agent searches 18 policy sections and
  answers from the closest matches.
- **A request for a human is not lost.** The ticket is saved before the email is sent, so it is still
  there if the email fails.

## Database schema

PostgreSQL has 5 tables. They are defined in [app/database.py](app/database.py).

```mermaid
erDiagram
    customers ||--o{ orders : places
    customers ||--o{ tickets : raises
    customers ||--o{ conversations : starts
    conversations ||--o{ messages : contains

    customers {
        int id PK
        string name
        string email UK
    }
    orders {
        int id PK
        string order_number UK
        int customer_id FK
        string product_name
        decimal total
        string status
        date expected_delivery
        date delivered_at
        boolean is_returnable
    }
    tickets {
        int id PK
        int customer_id FK
        string category
        string description
        string status
        datetime created_at
    }
    conversations {
        int id PK
        int customer_id FK
        string status
        datetime created_at
    }
    messages {
        int id PK
        int conversation_id FK
        string role
        string content
        datetime created_at
    }
```

| Table | What it stores |
|---|---|
| `customers` | Name and email of each customer |
| `orders` | Product, price, delivery dates and status: pending, shipped, delivered or cancelled |
| `tickets` | Problems and escalations for the support team |
| `conversations` | One row for each chat |
| `messages` | Each message in a chat, from the user or the assistant |

The store policies are not in PostgreSQL. They are stored in Qdrant, which searches by meaning.

## Testing

- **33 automated tests** cover the tools, API, security and failures. They run on every push.
- **30 evaluation questions** check whether the real agent chooses the right tool.

The first full evaluation scored 28 / 30. The agent was acting on unclear complaints instead of
asking for details. After fixing the prompt, it scored 30 / 30. The evaluation is small and checks
the choice of tool, not the wording of every reply.

## Setup

You need Git, Docker Desktop and a [Gemini API key](https://aistudio.google.com/apikey).

1. Download the project:

   ```
   git clone https://github.com/Tarunvarma07/shopease-support-agent.git
   cd shopease-support-agent
   ```

2. Copy the example settings file (on Windows Command Prompt, use `copy` instead of `cp`):

   ```
   cp .env.example .env
   ```

3. Open `.env` and fill in the values:

   | Setting | Needed? | Value |
   |---|---|---|
   | `GOOGLE_API_KEY` | Yes | Your Gemini API key |
   | `SECRET_KEY` | Yes | Any long random text with 32 or more characters |
   | `SMTP_EMAIL` | For emails | The Gmail address that sends escalation emails |
   | `SMTP_PASSWORD` | For emails | The app password for that Gmail account |
   | `SUPPORT_EMAIL` | For emails | The inbox that receives the emails |

4. Start the API and the database:

   ```
   docker compose up -d --build
   ```

5. Prepare the policy search (first time only):

   ```
   docker compose exec api python -m scripts.ingest_knowledge_base
   ```

To stop everything, run `docker compose down`.

## Usage

1. Create a token for a sample customer. The sample data has customers 1 to 10:

   ```
   docker compose exec api python -m app.api.auth 9
   ```

2. Open http://127.0.0.1:8001/docs, click **Authorize** and paste the token.

3. Send a message to `POST /api/v1/chat`:

   ```json
   { "message": "Where are my running shoes?" }
   ```

   The reply looks like this:

   ```json
   {
     "reply": "Your running shoes (order ORD-1006) have been shipped and are expected to be delivered by January 1, 2027.",
     "conversation_id": 1
   }
   ```

4. To continue the same chat, send the `conversation_id` with the next message:

   ```json
   { "message": "Can I return my smart watch?", "conversation_id": 1 }
   ```

**Endpoints**

| Endpoint | Use |
|---|---|
| `POST /api/v1/chat` | Send a message to the agent (needs a token) |
| `GET /health` | Check that the API is running |

**Error codes**

| Code | Meaning |
|---|---|
| 401 | The token is missing, fake or expired |
| 404 | The conversation does not exist or belongs to another customer |
| 422 | The message is empty or longer than 2,000 characters |
| 503 | Gemini or the database is unavailable |

## Project structure

```
shopease-support-agent/
├── app/
│   ├── agents/support_agent.py     # Prompt, tools and LangGraph workflow
│   ├── api/
│   │   ├── auth.py                 # Creates and checks tokens
│   │   └── chat.py                 # Chat endpoint
│   ├── schemas/chat.py             # Request and reply format
│   ├── services/
│   │   ├── conversations.py        # Saves and loads chats
│   │   └── notifications.py        # Sends escalation emails
│   ├── tools/
│   │   ├── orders.py               # Orders and return rules
│   │   ├── tickets.py              # Tickets and escalation
│   │   └── knowledge.py            # Policy search
│   ├── database.py                 # Tables and connection
│   └── main.py                     # Starts the API
├── data/
│   ├── knowledge_base/             # Store policies and FAQ
│   ├── processed/                  # Evaluation questions
│   └── seed/                       # Sample customers, orders and tickets
├── docs/                           # Architecture, data and project journey
├── scripts/                        # Load data, prepare the policy search, run the evaluation
├── tests/                          # Automated tests
├── .env.example                    # Example settings
├── docker-compose.yml              # Runs the API and the database
├── Dockerfile
└── requirements.txt
```

## Current limits

- ShopEase is a fictional store, so its customers, orders and policies are sample data.
- There is no login page. Tokens are created with a command.
- The agent sometimes escalates without asking for the reason first.

## Learn more

- [Architecture](docs/architecture.md): one message step by step, and the main decisions
- [Data](docs/data_pipeline.md): the sample data and how the policy search works
- [Project journey](docs/project_journey.md): the problems found while building it, and the fixes
