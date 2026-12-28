from pathlib import Path
from threading import Lock

from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from qdrant_client import QdrantClient

load_dotenv()

QDRANT_PATH = Path("data/qdrant")
COLLECTION = "policies"
EMBEDDING_MODEL = "gemini-embedding-001"

# Local Qdrant allows only one connection at a time
qdrant_lock = Lock()


def get_embeddings():
    return GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL)


def search_knowledge_base(question: str) -> list[dict]:
    """Return the 3 policy sections closest in meaning to the question."""
    vector = get_embeddings().embed_query(question)

    with qdrant_lock:
        client = QdrantClient(path=str(QDRANT_PATH))
        try:
            results = client.query_points(COLLECTION, query=vector, limit=3).points
        finally:
            client.close()

    return [result.payload for result in results]
