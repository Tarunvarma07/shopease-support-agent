# Architecture

## One message, step by step

```mermaid
sequenceDiagram
    participant C as Customer
    participant API as FastAPI
    participant DB as PostgreSQL
    participant A as Agent (Gemini)
    C->>API: message + token
    API->>API: read the customer ID from the token
    API->>DB: load the last 20 messages
    API->>A: chat history + new message
    loop until the agent can answer
        A->>DB: use a tool, such as order status
        DB-->>A: result
    end
    A-->>API: reply
    API->>DB: save the message and the reply
    API-->>C: reply + conversation ID
```

Policy questions use Qdrant instead of PostgreSQL. A step limit stops the loop if the agent keeps
using tools.

## The tools

| Tool | What it does |
|---|---|
| `list_my_orders` | Lists the customer's orders |
| `get_order_status` | Gets the status and delivery date of one order |
| `check_return_eligibility` | Checks the return rules in code |
| `search_knowledge_base` | Finds the 3 most relevant policy sections |
| `create_support_ticket` | Saves a problem for the support team |
| `escalate_to_human` | Saves a ticket, then emails the support team with the chat |

## Where the code is

| Folder | Job |
|---|---|
| `app/api` | The `/chat` endpoint and token check |
| `app/agents` | The prompt, the tools given to the AI, and the agent loop |
| `app/tools` | Orders, returns, tickets and policy search |
| `app/services` | Saved chats and email |
| `app/database.py` | The tables |

## Main decisions

- **Code enforces the rules, not the prompt.** The AI chooses a tool, but code decides whether an
  order can be returned and which customer's data is used.
- **One agent, not several.** Six tools are few enough for one agent, and extra agents would mean
  more AI calls.
- **The ticket is saved before the email is sent.** If the email fails, the request is not lost.
- **Tickets and escalations are different.** A normal ticket is only saved. An escalation also
  sends an email, because a person is needed now.
- **Qdrant runs from a folder, not a server.** That is enough for 18 policy sections. It allows one
  connection at a time, so a larger app would use a Qdrant server.

## When something fails

| Failure | What happens |
|---|---|
| Gemini or the database is down | 503 "Try again later"; the real error goes to the log |
| Gmail does not connect | 3 attempts; the ticket is already saved |
| Another customer's order or chat | "Not found" |
