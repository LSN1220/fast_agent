from pathlib import Path

from fast_agent.knowledge.embeddings import HashEmbeddingProvider
from fast_agent.knowledge.loader import load_text_document
from fast_agent.knowledge.splitter import split_text


def test_load_text_document_reads_markdown(tmp_path: Path):
    path = tmp_path / "product.md"
    path.write_text("# Product\nSupports RAG workflows.", encoding="utf-8")

    document = load_text_document(path)

    assert document.source == str(path)
    assert "Supports RAG" in document.content


def test_split_text_creates_overlapping_chunks():
    chunks = split_text("abcdefghij", chunk_size=4, overlap=1)

    assert chunks == ["abcd", "defg", "ghij"]


def test_hash_embedding_provider_is_deterministic():
    provider = HashEmbeddingProvider(dimensions=8)

    assert provider.embed("hello") == provider.embed("hello")
    assert len(provider.embed("hello")) == 8
