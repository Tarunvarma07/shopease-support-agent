from app.tools import knowledge
from scripts import ingest_knowledge_base as ingest_script


class FakeEmbeddings:
    """Simple stand-in for Gemini: counts a few words, so the test is free."""

    words = ["warranty", "payment", "password", "delivery"]

    def embed_query(self, text):
        return [text.lower().count(word) + 0.01 for word in self.words]

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]


def test_every_policy_file_has_sections():
    sources = {section["source"] for section in ingest_script.load_sections()}
    assert sources == {
        "faq.md",
        "payment_policy.md",
        "return_policy.md",
        "shipping_policy.md",
        "warranty_policy.md",
    }


def test_search_finds_the_right_policy(monkeypatch, tmp_path):
    for module in (knowledge, ingest_script):
        monkeypatch.setattr(module, "QDRANT_PATH", tmp_path)
        monkeypatch.setattr(module, "get_embeddings", FakeEmbeddings)

    ingest_script.ingest()
    results = knowledge.search_knowledge_base("How long is the warranty?")
    assert results[0]["source"] == "warranty_policy.md"
