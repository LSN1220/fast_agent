from __future__ import annotations

from fast_agent.components.rag.schemas import RAG_CONFIG_SCHEMA, RAG_INPUT_SCHEMA, RAG_OUTPUT_SCHEMA
from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult


class ChromaRagComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="rag",
        provider="chroma",
        version="0.1.0",
        display_name="Chroma RAG",
        description="Retrieve documents from Chroma",
        input_schema=RAG_INPUT_SCHEMA,
        output_schema=RAG_OUTPUT_SCHEMA,
        config_schema=RAG_CONFIG_SCHEMA,
    )

    def execute(self, input, config, context):
        query = input["query"]
        top_k = input.get("top_k") or config.get("default_top_k") or 5
        filters = input.get("filters")
        # RAG 依赖由 RunContext 注入，组件本身不创建全局 store，便于测试和替换 provider。
        embeddings = context.stores["embeddings"]
        vector_store = context.stores["vectors"]
        documents = vector_store.search(
            query_embedding=embeddings.embed(query),
            top_k=top_k,
            filters=filters,
        )
        citations = [
            # citations 是给 UI/API 展示来源用的稳定结构，V0 暂不计算精确 span。
            {
                "document_id": document["id"],
                "source": document.get("source"),
                "span": {"start": None, "end": None},
                "quote": document.get("content"),
                "metadata": document.get("metadata", {}),
            }
            for document in documents
        ]
        return ComponentResult.succeeded(
            output={"query": query, "documents": documents, "citations": citations},
            usage={"retrieval_count": len(documents), "rerank_count": 0},
        )
