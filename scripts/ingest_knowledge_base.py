"""Split the policy files into sections and store them in Qdrant."""

from pathlib import Path

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams

from app.tools.knowledge import COLLECTION, QDRANT_PATH, get_embeddings

KNOWLEDGE_DIR = Path("data/knowledge_base")


def split_into_sections(text: str, source: str) -> list[dict]:
    """Split a policy at each '## ' heading, so every section covers one topic."""
    title, *sections = text.split("\n## ")
    title = title.removeprefix("# ").strip()
    return [
        {"source": source, "text": f"{title} - {section.strip()}"} for section in sections
    ]


def load_sections() -> list[dict]:
    sections = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        sections += split_into_sections(path.read_text(encoding="utf-8"), path.name)
    return sections


def ingest():
    sections = load_sections()
    vectors = get_embeddings().embed_documents([section["text"] for section in sections])

    client = QdrantClient(path=str(QDRANT_PATH))
    # Start fresh each time, so old policy text is never left behind
    if client.collection_exists(COLLECTION):
        client.delete_collection(COLLECTION)
    client.create_collection(
        COLLECTION,
        vectors_config=VectorParams(size=len(vectors[0]), distance=Distance.COSINE),
    )
    client.upsert(
        COLLECTION,
        [
            PointStruct(id=i, vector=vector, payload=section)
            for i, (vector, section) in enumerate(zip(vectors, sections))
        ],
    )
    client.close()
    print(f"Stored {len(sections)} policy sections")


if __name__ == "__main__":
    ingest()
