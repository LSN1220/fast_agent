from __future__ import annotations

from collections import defaultdict, deque
from typing import Any
from uuid import uuid4

from fast_agent.core.components.base import ComponentError, ComponentResult, ComponentStatus, ErrorType
from fast_agent.core.components.registry import ComponentRegistry
from fast_agent.core.runtime.context import RunContext
from fast_agent.core.workflow.mapping import MappingResolutionError, resolve_mapping
from fast_agent.core.workflow.models import Edge, Node, WorkflowDefinition
from fast_agent.core.workflow.state import NodeState, RunResult, RunState
from fast_agent.core.workflow.validator import WorkflowValidationError, validate_workflow


class WorkflowEngine:
    def __init__(self, registry: ComponentRegistry, stores: dict[str, Any] | None = None, secrets=None) -> None:
        self.registry = registry
        self.stores = stores or {}
        self.secrets = secrets

    def run(self, workflow: WorkflowDefinition, inputs: dict) -> RunResult:
        validate_workflow(workflow, self.registry)
        run_id = f"run_{uuid4().hex}"
        state = RunState(
            run_id=run_id,
            workflow_id=workflow.id,
            status="running",
            inputs=inputs,
        )

        edges_by_target = self._edges_by_target(workflow.edges)
        output_edges = [edge for edge in workflow.edges if edge.to == "output"]

        for node in self._topological_nodes(workflow):
            node_input = {}
            for edge in edges_by_target.get(node.id, []):
                try:
                    # 每个节点的 input 都由入边 mapping 从 RunState 生成，节点之间不直接互相调用。
                    node_input.update(resolve_mapping(edge.mapping, state.as_mapping_state()))
                except MappingResolutionError as exc:
                    error = self._mapping_error(exc)
                    state.nodes[node.id] = NodeState(
                        status=ComponentStatus.FAILED,
                        inputs=node_input,
                        error=error,
                    )
                    return self._failed_result(state, error)

            component_cls = self.registry.resolve(node.type, node.provider or "", node.version or "")
            component = component_cls()
            context = RunContext(
                run_id=run_id,
                workflow_id=workflow.id,
                node_id=node.id,
                stores=self.stores,
                secrets=self.secrets,
            )
            try:
                result = component.execute(node_input, node.config, context)
            except Exception as exc:
                # 组件应主动返回 ComponentResult.failed；这里是最后兜底，避免单个组件异常打断整个进程。
                result = ComponentResult.failed(
                    ComponentError(
                        code="component_exception",
                        message=f"Component {node.id} raised an exception: {exc}",
                        type=ErrorType.INTERNAL_ERROR,
                    )
                )
            state.nodes[node.id] = NodeState(
                status=result.status,
                inputs=node_input,
                outputs=result.output or {},
                error=result.error,
                usage=result.usage,
                metadata=result.metadata,
            )

            if result.status == ComponentStatus.FAILED:
                state.status = "failed"
                if result.error:
                    state.errors.append(result.error)
                return RunResult(
                    run_id=run_id,
                    workflow_id=workflow.id,
                    status=state.status,
                    outputs={},
                    state=state,
                )

        outputs = {}
        for edge in output_edges:
            try:
                # output 是一种虚拟终点，不执行组件，只把运行状态中的字段映射成最终结果。
                outputs.update(resolve_mapping(edge.mapping, state.as_mapping_state()))
            except MappingResolutionError as exc:
                error = self._mapping_error(exc)
                return self._failed_result(state, error)
        state.outputs = outputs
        state.status = "succeeded"
        return RunResult(run_id=run_id, workflow_id=workflow.id, status="succeeded", outputs=outputs, state=state)

    @staticmethod
    def _mapping_error(exc: MappingResolutionError) -> ComponentError:
        return ComponentError(
            code="mapping_resolution_error",
            message=f"Mapping resolution failed: {exc}",
            type=ErrorType.VALIDATION_ERROR,
        )

    @staticmethod
    def _failed_result(state: RunState, error: ComponentError) -> RunResult:
        state.status = "failed"
        state.errors.append(error)
        return RunResult(
            run_id=state.run_id,
            workflow_id=state.workflow_id,
            status=state.status,
            outputs={},
            state=state,
        )

    @staticmethod
    def _edges_by_target(edges: list[Edge]) -> dict[str, list[Edge]]:
        grouped: dict[str, list[Edge]] = defaultdict(list)
        for edge in edges:
            grouped[edge.to].append(edge)
        return grouped

    @staticmethod
    def _topological_nodes(workflow: WorkflowDefinition) -> list[Node]:
        # 拓扑排序保证上游节点先执行；validator 已经做过校验，这里仍保留 cycle 兜底。
        node_by_id = {node.id: node for node in workflow.nodes}
        indegree = {node.id: 0 for node in workflow.nodes}
        children: dict[str, list[str]] = defaultdict(list)
        for edge in workflow.edges:
            if edge.to in indegree and edge.from_ in node_by_id:
                indegree[edge.to] += 1
            if edge.from_ in node_by_id and edge.to in node_by_id:
                children[edge.from_].append(edge.to)

        queue = deque([node_id for node_id, count in indegree.items() if count == 0])
        ordered = []
        while queue:
            node_id = queue.popleft()
            ordered.append(node_by_id[node_id])
            for child in children[node_id]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    queue.append(child)
        if len(ordered) != len(workflow.nodes):
            raise WorkflowValidationError("Workflow graph contains a cycle")
        return ordered
