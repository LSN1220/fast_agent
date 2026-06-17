from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb


class ChromaVectorStore:
    def __init__(self, path: str | Path, collection: str) -> None:
        self.client = chromadb.PersistentClient(path=str(path))
        self.collection = self.client.get_or_create_collection(collection)

    def upsert_chunks(self, kb_id: str, chunks: list[dict[str, Any]]) -> None:
        self.collection.upsert(
            ids=[chunk["chunk_id"] for chunk in chunks],
            documents=[chunk["content"] for chunk in chunks],
            embeddings=[chunk["embedding"] for chunk in chunks],
            metadatas=[
                {
                    **chunk.get("metadata", {}),
                    "kb_id": kb_id,
                    "chunk_id": chunk["chunk_id"],
                }
                for chunk in chunks
            ],
        )

    def search(
        self,
        query_embedding: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=filters or None,
        )
        documents = result.get("documents", [[]])[0]
        ids = result.get("ids", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        rows = []
        for index, chunk_id in enumerate(ids):
            distance = distances[index] if index < len(distances) else None
            metadata = metadatas[index] or {}
            rows.append(
                {
                    "id": chunk_id,
                    "content": documents[index],
                    # Chroma 默认返回 distance；V0 转成越大越好的简易 score，方便上层统一展示。
                    "score": 1.0 - distance if isinstance(distance, (int, float)) else None,
                    "metadata": metadata,
                    "source": metadata.get("source"),
                }
            )
        return rows
