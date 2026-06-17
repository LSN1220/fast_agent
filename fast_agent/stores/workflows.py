from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fast_agent.core.workflow.models import WorkflowDefinition


class SQLiteWorkflowStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def save_workflow(self, workflow: WorkflowDefinition) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert or replace into workflows(id, name, definition_json) values (?, ?, ?)",
                (workflow.id, workflow.name, workflow.model_dump_json(by_alias=True)),
            )

    def get_workflow(self, workflow_id: str) -> WorkflowDefinition:
        with self._connect() as conn:
            row = conn.execute(
                "select definition_json from workflows where id = ?",
                (workflow_id,),
            ).fetchone()
        if row is None:
            raise KeyError(workflow_id)
        return WorkflowDefinition.model_validate(json.loads(row["definition_json"]))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                "create table if not exists workflows (id text primary key, name text not null, definition_json text not null)"
            )

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
