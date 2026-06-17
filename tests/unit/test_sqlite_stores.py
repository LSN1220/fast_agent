from pathlib import Path

from fast_agent.core.workflow.models import WorkflowDefinition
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


def test_sqlite_run_store_round_trip(tmp_path: Path):
    store = SQLiteRunStore(tmp_path / "app.db")
    run_id = store.create_run("rag_qa", {"question": "x"})
    store.complete_run(run_id, {"answer": "y"})

    run = store.get_run(run_id)

    assert run["workflow_id"] == "rag_qa"
    assert run["status"] == "succeeded"
    assert run["outputs"] == {"answer": "y"}


def test_sqlite_knowledge_store_records_document_and_chunks(tmp_path: Path):
    store = SQLiteKnowledgeStore(tmp_path / "app.db")
    store.create_knowledge_base("default", "Default KB")
    document_id = store.add_document("default", "product.md", "Product content")
    store.save_chunk_metadata(document_id, "chunk_1", "Product content", {"source": "product.md"})

    docs = store.list_documents("default")
    chunks = store.list_chunks(document_id)

    assert docs[0]["id"] == document_id
    assert chunks[0]["chunk_id"] == "chunk_1"


def test_env_secret_store_resolves_environment_variable(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "secret")
    store = EnvSecretStore()

    assert store.resolve("${OPENAI_API_KEY}") == "secret"
    assert store.resolve("plain") == "plain"
