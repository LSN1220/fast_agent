from pathlib import Path

from fast_agent.components.rag.chroma import ChromaRagComponent
from fast_agent.core.runtime.context import RunContext
from fast_agent.knowledge.embeddings import HashEmbeddingProvider
from fast_agent.stores.vectors import ChromaVectorStore


def test_chroma_rag_component_returns_documents_and_citations(tmp_path: Path):
    vector_store = ChromaVectorStore(path=tmp_path / "chroma", collection="default")
    embeddings = HashEmbeddingProvider(dimensions=16)
    vector_store.upsert_chunks(
        kb_id="default",
        chunks=[
            {
                "chunk_id": "chunk_1",
                "content": "Fast Agent supports JSON workflows.",
                "metadata": {"source": "product.md"},
                "embedding": embeddings.embed("Fast Agent supports JSON workflows."),
            }
        ],
    )
    component = ChromaRagComponent()
    context = RunContext(
        run_id="run_1",
        workflow_id="rag_qa",
        stores={"vectors": vector_store, "embeddings": embeddings},
    )

    result = component.execute(
        {"query": "What workflows are supported?", "knowledge_base_ids": ["default"], "top_k": 1},
        {},
        context,
    )

    assert result.status == "succeeded"
    assert result.output["documents"][0]["id"] == "chunk_1"
    assert result.output["citations"][0]["document_id"] == "chunk_1"
    assert result.usage["retrieval_count"] == 1
