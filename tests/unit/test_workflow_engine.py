from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult
from fast_agent.core.components.registry import ComponentRegistry
from fast_agent.core.workflow.engine import WorkflowEngine
from fast_agent.core.workflow.models import WorkflowDefinition


class UpperComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="text",
        provider="upper",
        version="0.1.0",
        display_name="Upper",
        description="Uppercase text",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded({"text": input["text"].upper()}, usage={"calls": 1})


def test_engine_executes_single_node_workflow():
    registry = ComponentRegistry()
    registry.register(UpperComponent)
    workflow = WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "upper_flow",
            "name": "Upper Flow",
            "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "outputs": {
                "schema": {
                    "type": "object",
                    "properties": {"answer": {"type": "string"}},
                    "required": ["answer"],
                }
            },
            "nodes": [
                {
                    "id": "upper",
                    "type": "text",
                    "provider": "upper",
                    "version": "0.1.0",
                    "config": {},
                }
            ],
            "edges": [
                {"from": "input", "to": "upper", "mapping": {"text": "$.inputs.question"}},
                {"from": "upper", "to": "output", "mapping": {"answer": "$.nodes.upper.outputs.text"}},
            ],
        }
    )

    result = WorkflowEngine(registry=registry).run(workflow, {"question": "hello"})

    assert result.status == "succeeded"
    assert result.outputs == {"answer": "HELLO"}
    assert result.state.nodes["upper"].usage == {"calls": 1}
