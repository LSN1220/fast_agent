from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RunContext(BaseModel):
    run_id: str
    workflow_id: str
    node_id: str | None = None
    stores: dict[str, Any] = Field(default_factory=dict)
    secrets: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)
