from __future__ import annotations

from fast_agent.core.components.registry import ComponentNotFoundError, ComponentRegistry
from fast_agent.core.workflow.models import WorkflowDefinition


class WorkflowValidationError(ValueError):
    pass


SYSTEM_NODE_IDS = {"input", "output"}


def validate_workflow(workflow: WorkflowDefinition, registry: ComponentRegistry) -> None:
    node_ids = [node.id for node in workflow.nodes]
    all_ids = set(node_ids) | SYSTEM_NODE_IDS

    if len(node_ids) != len(set(node_ids)):
        raise WorkflowValidationError("Duplicate node id found")
    if reserved_ids := set(node_ids) & SYSTEM_NODE_IDS:
        raise WorkflowValidationError(f"Reserved node id found: {next(iter(reserved_ids))}")

    for node in workflow.nodes:
        try:
            registry.resolve(node.type, node.provider or "", node.version or "")
        except ComponentNotFoundError as exc:
            raise WorkflowValidationError(str(exc)) from exc

    adjacency: dict[str, list[str]] = {node_id: [] for node_id in all_ids}
    for edge in workflow.edges:
        if edge.from_ not in all_ids:
            raise WorkflowValidationError(f"Unknown edge source: {edge.from_}")
        if edge.to not in all_ids:
            raise WorkflowValidationError(f"Unknown edge target: {edge.to}")
        if edge.to == "input":
            raise WorkflowValidationError("Invalid edge: input may only be an edge source")
        if edge.from_ == "output":
            raise WorkflowValidationError("Invalid edge: output may only be an edge target")
        if edge.from_ == "input" and edge.to == "output":
            raise WorkflowValidationError("Invalid edge: input cannot connect directly to output")
        adjacency.setdefault(edge.from_, []).append(edge.to)

    _assert_acyclic(adjacency)


def _assert_acyclic(adjacency: dict[str, list[str]]) -> None:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node_id: str) -> None:
        if node_id in visiting:
            raise WorkflowValidationError("Workflow graph contains a cycle")
        if node_id in visited:
            return
        visiting.add(node_id)
        for child in adjacency.get(node_id, []):
            visit(child)
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in list(adjacency):
        visit(node_id)
