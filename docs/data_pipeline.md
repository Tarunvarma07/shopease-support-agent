# Data

The project uses three kinds of data, and each has one job.

| Data | Where it is stored | Used for |
|---|---|---|
| Customers, orders, tickets and chats | PostgreSQL | Questions about one customer |
| Store policies | Qdrant | Questions with the same answer for everyone |
| Bitext customer questions | A CSV file, not in Git | Testing only, never for answers |

## Store data

`scripts/generate_seed_data.py` creates 10 customers, 30 orders and 5 tickets as JSON files.
`scripts/load_seed_data.py` puts them in PostgreSQL, and does nothing if data is already there.

The order dates are fixed when the files are created. After some weeks, every delivered order is
past the 7-day return period. To get new dates, generate the files again and load them into an
empty database.

| Table | Belongs to |
|---|---|
| `customers` | - |
| `orders`, `tickets`, `conversations` | One customer |
| `messages` | One conversation |

## Policies (RAG)

```mermaid
flowchart LR
    F[5 policy files] --> S[18 sections]
    S --> E[Gemini embeddings]
    E --> Q[(Qdrant)]
    U[Customer question] --> V[Gemini embedding]
    V --> Q
    Q --> R[3 closest sections]
    R --> A[Agent writes the answer]
```

1. Each policy file is split at its `##` headings, so a section covers one topic.
2. Gemini turns each section into a list of 3,072 numbers that represents its meaning.
3. A question is turned into numbers the same way, and Qdrant finds the 3 closest sections.

After changing a policy, run `scripts/ingest_knowledge_base.py` again. The return period is also
set in `app/tools/orders.py`, so change both.

## Test questions

The [Bitext customer support dataset](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset)
has 26,872 rows and 27 topics. Its answers are not ShopEase's rules, so they are never shown to
customers. Some of its questions, with real typos, are in the evaluation. The rest of the 30
questions were written for this store, because the dataset has nothing about return eligibility.
