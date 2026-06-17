from pathlib import Path

import pytest

from fast_agent.knowledge.embeddings import HashEmbeddingProvider
from fast_agent.knowledge.loader import load_text_document
from fast_agent.knowledge.splitter import split_text


def test_load_text_document_reads_markdown(tmp_path: Path):
    path = tmp_path / "product.md"
    path.write_text("# Product\nSupports RAG workflows.", encoding="utf-8")

    document = load_text_document(path)

    assert document.source == str(path)
    assert "Supports RAG" in document.content


@pytest.mark.parametrize("suffix", [".txt", ".md", ".markdown"])
def test_load_text_document_accepts_text_and_markdown_suffixes(tmp_path: Path, suffix: str):
    path = tmp_path / f"product{suffix}"
    path.write_text("Supports RAG workflows.", encoding="utf-8")

    document = load_text_document(path)

    assert document.source == str(path)
    assert document.content == "Supports RAG workflows."


def test_load_text_document_rejects_unsupported_suffix(tmp_path: Path):
    path = tmp_path / "product.pdf"
    path.write_text("pretend pdf bytes", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported text document type"):
        load_text_document(path)


def test_split_text_creates_overlapping_chunks():
    chunks = split_text("abcdefghij", chunk_size=4, overlap=1)

    assert chunks == ["abcd", "defg", "ghij"]


def test_split_text_returns_empty_list_for_empty_text():
    assert split_text("", chunk_size=4, overlap=1) == []


def test_split_text_keeps_short_text_in_one_chunk():
    assert split_text("abc", chunk_size=4, overlap=1) == ["abc"]


def test_split_text_keeps_exact_chunk_size_text_in_one_chunk():
    assert split_text("abcd", chunk_size=4, overlap=1) == ["abcd"]


def test_split_text_chunks_without_overlap():
    assert split_text("abcdefgh", chunk_size=4, overlap=0) == ["abcd", "efgh"]


@pytest.mark.parametrize("chunk_size", [0, -1])
def test_split_text_rejects_non_positive_chunk_size(chunk_size: int):
    with pytest.raises(ValueError, match="chunk_size must be positive"):
        split_text("abc", chunk_size=chunk_size, overlap=0)


def test_split_text_rejects_negative_overlap():
    with pytest.raises(ValueError, match="overlap must be non-negative"):
        split_text("abc", chunk_size=4, overlap=-1)


@pytest.mark.parametrize("overlap", [4, 5])
def test_split_text_rejects_overlap_greater_than_or_equal_to_chunk_size(overlap: int):
    with pytest.raises(ValueError, match="overlap must be smaller than chunk_size"):
        split_text("abc", chunk_size=4, overlap=overlap)


def test_hash_embedding_provider_is_deterministic():
    provider = HashEmbeddingProvider(dimensions=8)

    assert provider.embed("hello") == provider.embed("hello")
    assert len(provider.embed("hello")) == 8


@pytest.mark.parametrize("dimensions", [0, -1])
def test_hash_embedding_provider_rejects_non_positive_dimensions(dimensions: int):
    with pytest.raises(ValueError, match="dimensions must be positive"):
        HashEmbeddingProvider(dimensions=dimensions)


def test_hash_embedding_provider_values_are_float_range_and_input_sensitive():
    provider = HashEmbeddingProvider(dimensions=8)

    hello_embedding = provider.embed("hello")
    goodbye_embedding = provider.embed("goodbye")

    assert all(isinstance(value, float) for value in hello_embedding)
    assert all(-1.0 <= value <= 1.0 for value in hello_embedding)
    assert hello_embedding != goodbye_embedding
