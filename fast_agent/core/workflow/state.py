from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from fast_agent.core.components.base import ComponentError


class NodeState(BaseModel):
    status: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    error: ComponentError | None = None
    usage: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RunState(BaseModel):
    run_id: str
    workflow_id: str
    status: str
    inputs: dict[str, Any]
    nodes: dict[str, NodeState] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    errors: list[ComponentError] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def as_mapping_state(self) -> dict[str, Any]:
        # 这是 workflow edge mapping 能看到的状态视图；新增可映射字段时优先在这里显式暴露。
        return {
            "inputs": self.inputs,
            "nodes": {
                node_id: {
                    "status": node.status,
                    "inputs": node.inputs,
                    "outputs": node.outputs,
                    "error": node.error.model_dump() if node.error else None,
                    # usage 单独暴露，方便 workflow 把 token 或检索次数映射到最终输出。
                    "usage": node.usage,
                    "metadata": node.metadata,
                }
                for node_id, node in self.nodes.items()
            },
            "outputs": self.outputs,
            "metadata": self.metadata,
        }


class RunResult(BaseModel):
    run_id: str
    workflow_id: str
    status: str
    outputs: dict[str, Any]
    state: RunState
