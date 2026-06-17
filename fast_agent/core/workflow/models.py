from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class SchemaBlock(BaseModel):
    schema: dict[str, Any]


class Node(BaseModel):
    id: str
    type: str
    provider: str | None = None
    version: str | None = None
    name: str | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_provider_version_for_non_system_nodes(self) -> "Node":
        if self.type not in {"input", "output"}:
            if not self.provider or not self.version:
                raise ValueError("provider and version are required for non-system nodes")
        return self


class Edge(BaseModel):
    from_: str = Field(alias="from")
    to: str
    mapping: dict[str, str]

    @field_validator("mapping")
    @classmethod
    def mapping_must_not_be_empty(cls, value: dict[str, str]) -> dict[str, str]:
        if not value:
            raise ValueError("edge mapping must not be empty")
        return value


class WorkflowDefinition(BaseModel):
    schema_version: str
    id: str
    name: str
    description: str | None = None
    inputs: SchemaBlock
    outputs: SchemaBlock
    nodes: list[Node]
    edges: list[Edge]
    metadata: dict[str, Any] = Field(default_factory=dict)
