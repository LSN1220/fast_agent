from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from uuid import uuid4


class SQLiteKnowledgeStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def create_knowledge_base(self, kb_id: str, name: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert or replace into knowledge_bases(id, name) values (?, ?)",
                (kb_id, name),
            )

    def add_document(self, kb_id: str, source: str, content: str) -> str:
        document_id = f"doc_{uuid4().hex}"
        with self._connect() as conn:
            conn.execute(
                "insert into documents(id, kb_id, source, content) values (?, ?, ?, ?)",
                (document_id, kb_id, source, content),
            )
        return document_id

    def list_documents(self, kb_id: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("select * from documents where kb_id = ? order by id", (kb_id,)).fetchall()
        return [dict(row) for row in rows]

    def save_chunk_metadata(
        self,
        document_id: str,
        chunk_id: str,
        content: str,
        metadata: dict,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert or replace into chunks(chunk_id, document_id, content, metadata_json) values (?, ?, ?, ?)",
                (chunk_id, document_id, content, json.dumps(metadata)),
            )

    def list_chunks(self, document_id: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("select * from chunks where document_id = ? order by chunk_id", (document_id,)).fetchall()
        return [
            {
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "content": row["content"],
                "metadata": json.loads(row["metadata_json"]),
            }
            for row in rows
        ]

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("create table if not exists knowledge_bases (id text primary key, name text not null)")
            conn.execute(
                """
                create table if not exists documents (
                  id text primary key,
                  kb_id text not null,
                  source text not null,
                  content text not null,
                  foreign key (kb_id) references knowledge_bases(id)
                )
                """
            )
            conn.execute(
                """
                create table if not exists chunks (
                  chunk_id text primary key,
                  document_id text not null,
                  content text not null,
                  metadata_json text not null,
                  foreign key (document_id) references documents(id)
                )
                """
            )

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("pragma foreign_keys = on")
        conn.row_factory = sqlite3.Row
        return conn
