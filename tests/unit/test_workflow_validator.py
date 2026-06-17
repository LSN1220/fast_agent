import pytest

from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult
from fast_agent.core.components.registry import ComponentRegistry
from fast_agent.core.workflow.models import WorkflowDefinition
from fast_agent.core.workflow.validator import WorkflowValidationError, validate_workflow


class RagComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="rag",
        provider="chroma",
        version="0.1.0",
        display_name="Chroma RAG",
        description="Test RAG",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded({})


def make_registry():
    registry = ComponentRegistry()
    registry.register(RagComponent)
    return registry


def make_workflow(edges=None):
    return WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "rag_qa",
            "name": "RAG QA",
            "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "outputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "nodes": [
                {
                    "id": "retrieve_docs",
                    "type": "rag",
                    "provider": "chroma",
                    "version": "0.1.0",
                    "config": {},
                }
            ],
            "edges": edges
            or [
                {
                    "from": "input",
                    "to": "retrieve_docs",
                    "mapping": {"query": "$.inputs.question"},
                }
            ],
        }
    )


def test_valid_workflow_passes_validation():
    validate_workflow(make_workflow(), make_registry())


def test_duplicate_node_ids_rejected():
    workflow = make_workflow()
    workflow.nodes.append(workflow.nodes[0])

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "Duplicate node id" in str(exc.value)


@pytest.mark.parametrize("reserved_id", ["input", "output"])
def test_reserved_node_ids_rejected(reserved_id):
    workflow = make_workflow()
    workflow.nodes[0].id = reserved_id

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "Reserved node id" in str(exc.value)


def test_input_type_with_non_reserved_id_requires_registered_component():
    workflow = make_workflow()
    workflow.nodes[0].type = "input"

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, ComponentRegistry())

    assert "not registered" in str(exc.value)


def test_cycle_rejected():
    workflow = make_workflow(
        [
            {"from": "input", "to": "retrieve_docs", "mapping": {"query": "$.inputs.question"}},
            {"from": "retrieve_docs", "to": "retrieve_docs", "mapping": {"query": "$.inputs.question"}},
        ]
    )

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "cycle" in str(exc.value).lower()


def test_unknown_edge_source_rejected():
    workflow = make_workflow(
        [
            {"from": "missing", "to": "retrieve_docs", "mapping": {"query": "$.inputs.question"}},
        ]
    )

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "Unknown edge source" in str(exc.value)


def test_unknown_edge_target_rejected():
    workflow = make_workflow(
        [
            {"from": "input", "to": "missing", "mapping": {"query": "$.inputs.question"}},
        ]
    )

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "Unknown edge target" in str(exc.value)


@pytest.mark.parametrize(
    "edge",
    [
        {"from": "retrieve_docs", "to": "input", "mapping": {"query": "$.inputs.question"}},
        {"from": "output", "to": "retrieve_docs", "mapping": {"query": "$.inputs.question"}},
        {"from": "input", "to": "output", "mapping": {"answer": "$.inputs.question"}},
    ],
)
def test_invalid_system_endpoint_direction_rejected(edge):
    workflow = make_workflow([edge])

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "Invalid edge" in str(exc.value)


def test_unregistered_component_rejected():
    workflow = make_workflow()

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, ComponentRegistry())

    assert "not registered" in str(exc.value)
