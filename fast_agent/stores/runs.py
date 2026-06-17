from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from uuid import uuid4


class SQLiteRunStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def create_run(self, workflow_id: str, inputs: dict) -> str:
        run_id = f"run_{uuid4().hex}"
        with self._connect() as conn:
            conn.execute(
                "insert into runs(id, workflow_id, status, inputs_json, outputs_json) values (?, ?, ?, ?, ?)",
                (run_id, workflow_id, "running", json.dumps(inputs), json.dumps({})),
            )
        return run_id

    def complete_run(self, run_id: str, outputs: dict) -> None:
        with self._connect() as conn:
            cursor = conn.execute(
                "update runs set status = ?, outputs_json = ? where id = ?",
                ("succeeded", json.dumps(outputs), run_id),
            )
        if cursor.rowcount == 0:
            raise KeyError(run_id)

    def fail_run(self, run_id: str, error: dict) -> None:
        with self._connect() as conn:
            cursor = conn.execute(
                "update runs set status = ?, error_json = ? where id = ?",
                ("failed", json.dumps(error), run_id),
            )
        if cursor.rowcount == 0:
            raise KeyError(run_id)

    def get_run(self, run_id: str) -> dict:
        with self._connect() as conn:
            row = conn.execute("select * from runs where id = ?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(run_id)
        return {
            "id": row["id"],
            "workflow_id": row["workflow_id"],
            "status": row["status"],
            "inputs": json.loads(row["inputs_json"]),
            "outputs": json.loads(row["outputs_json"]),
            "error": json.loads(row["error_json"]) if row["error_json"] else None,
        }

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                create table if not exists runs (
                  id text primary key,
                  workflow_id text not null,
                  status text not null,
                  inputs_json text not null,
                  outputs_json text not null,
                  error_json text
                )
                """
            )

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
