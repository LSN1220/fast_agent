import sqlite3
from types import SimpleNamespace
from pathlib import Path

import pytest

from fast_agent.core.workflow.models import WorkflowDefinition
import fast_agent.stores.knowledge as knowledge_store_module
from fast_agent.stores.knowledge import SQLiteKnowledgeStore
from fast_agent.stores.runs import SQLiteRunStore
from fast_agent.stores.secrets import EnvSecretStore
from fast_agent.stores.workflows import SQLiteWorkflowStore


def sample_workflow():
    return WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "rag_qa",
            "name": "RAG QA",
            "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "outputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "nodes": [],
            "edges": [],
        }
    )


def test_sqlite_workflow_store_round_trip(tmp_path: Path):
    store = SQLiteWorkflowStore(tmp_path / "app.db")
    store.save_workflow(sample_workflow())

    loaded = store.get_workflow("rag_qa")

    assert loaded.id == "rag_qa"
    assert loaded.name == "RAG QA"


def test_sqlite_stores_create_parent_directories(tmp_path: Path):
    db_path = tmp_path / "data" / "app.db"

    SQLiteWorkflowStore(db_path)
    SQLiteRunStore(db_path)
    SQLiteKnowledgeStore(db_path)

    assert db_path.exists()


def test_sqlite_run_store_round_trip(tmp_path: Path):
    store = SQLiteRunStore(tmp_path / "app.db")
    run_id = store.create_run("rag_qa", {"question": "x"})
    store.complete_run(run_id, {"answer": "y"})

    run = store.get_run(run_id)

    assert run["workflow_id"] == "rag_qa"
    assert run["status"] == "succeeded"
    assert run["outputs"] == {"answer": "y"}


def test_sqlite_run_store_update_misses_raise_key_error(tmp_path: Path):
    store = SQLiteRunStore(tmp_path / "app.db")

    with pytest.raises(KeyError, match="missing"):
        store.complete_run("missing", {"answer": "y"})

    with pytest.raises(KeyError, match="missing"):
        store.fail_run("missing", {"code": "X"})


def test_sqlite_run_store_failed_run_round_trip(tmp_path: Path):
    store = SQLiteRunStore(tmp_path / "app.db")
    run_id = store.create_run("rag_qa", {"question": "x"})

    store.fail_run(run_id, {"code": "X"})
    run = store.get_run(run_id)

    assert run["status"] == "failed"
    assert run["error"] == {"code": "X"}


def test_sqlite_knowledge_store_records_document_and_chunks(tmp_path: Path):
    store = SQLiteKnowledgeStore(tmp_path / "app.db")
    store.create_knowledge_base("default", "Default KB")
    document_id = store.add_document("default", "product.md", "Product content")
    store.save_chunk_metadata(document_id, "chunk_1", "Product content", {"source": "product.md"})

    docs = store.list_documents("default")
    chunks = store.list_chunks(document_id)

    assert docs[0]["id"] == document_id
    assert chunks[0]["chunk_id"] == "chunk_1"


def test_sqlite_knowledge_store_enforces_parent_integrity(tmp_path: Path):
    store = SQLiteKnowledgeStore(tmp_path / "app.db")

    with pytest.raises(sqlite3.IntegrityError):
        store.add_document("missing", "product.md", "Product content")

    with pytest.raises(sqlite3.IntegrityError):
        store.save_chunk_metadata("missing", "chunk_1", "Product content", {})


def test_sqlite_knowledge_store_lists_are_deterministically_ordered(tmp_path: Path, monkeypatch):
    ids = iter(["b", "a"])
    monkeypatch.setattr(knowledge_store_module, "uuid4", lambda: SimpleNamespace(hex=next(ids)))
    store = SQLiteKnowledgeStore(tmp_path / "app.db")
    store.create_knowledge_base("default", "Default KB")
    store.add_document("default", "b.md", "B")
    first_document_id = store.add_document("default", "a.md", "A")
    store.save_chunk_metadata(first_document_id, "chunk_b", "B", {})
    store.save_chunk_metadata(first_document_id, "chunk_a", "A", {})

    docs = store.list_documents("default")
    chunks = store.list_chunks(first_document_id)

    assert [doc["id"] for doc in docs] == ["doc_a", "doc_b"]
    assert [chunk["chunk_id"] for chunk in chunks] == ["chunk_a", "chunk_b"]


def test_env_secret_store_resolves_environment_variable(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "secret")
    store = EnvSecretStore()

    assert store.resolve("${OPENAI_API_KEY}") == "secret"
    assert store.resolve("plain") == "plain"


def test_env_secret_store_missing_environment_variable_is_clear(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    store = EnvSecretStore()

    with pytest.raises(KeyError, match="Missing environment variable: OPENAI_API_KEY"):
        store.resolve("${OPENAI_API_KEY}")
