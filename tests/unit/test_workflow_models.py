import pytest
from pydantic import ValidationError

from fast_agent.core.workflow.models import Edge, Node, WorkflowDefinition


def test_schema_block_is_exported_from_workflow_package():
    from fast_agent.core.workflow import SchemaBlock

    schema_block = SchemaBlock.model_validate({"schema": {"type": "object"}})

    assert schema_block.schema == {"type": "object"}


def test_workflow_definition_parses_minimal_rag_shape():
    workflow = WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "rag_qa",
            "name": "RAG QA",
            "inputs": {
                "schema": {
                    "type": "object",
                    "properties": {"question": {"type": "string"}},
                    "required": ["question"],
                }
            },
            "outputs": {
                "schema": {
                    "type": "object",
                    "properties": {"answer": {"type": "string"}},
                    "required": ["answer"],
                }
            },
            "nodes": [
                {
                    "id": "retrieve_docs",
                    "type": "rag",
                    "provider": "chroma",
                    "version": "0.1.0",
                    "config": {},
                }
            ],
            "edges": [
                {
                    "from": "input",
                    "to": "retrieve_docs",
                    "mapping": {"query": "$.inputs.question"},
                }
            ],
        }
    )

    assert workflow.id == "rag_qa"
    assert workflow.nodes[0].type == "rag"
    assert workflow.edges[0].mapping == {"query": "$.inputs.question"}


def test_node_requires_type_provider_version_for_non_system_nodes():
    with pytest.raises(ValidationError):
        Node.model_validate({"id": "bad", "type": "llm", "provider": "openai_compatible"})


def test_edge_rejects_empty_mapping():
    with pytest.raises(ValidationError):
        Edge.model_validate({"from": "a", "to": "b", "mapping": {}})
