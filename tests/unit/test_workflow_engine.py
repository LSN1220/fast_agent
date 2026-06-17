from fast_agent.core.components.base import (
    BaseComponent,
    ComponentError,
    ComponentMetadata,
    ComponentResult,
    ErrorType,
)
from fast_agent.core.components.registry import ComponentRegistry
from fast_agent.core.workflow.engine import WorkflowEngine
from fast_agent.core.workflow.models import WorkflowDefinition


def component_metadata(provider: str, display_name: str) -> ComponentMetadata:
    return ComponentMetadata(
        type="text",
        provider=provider,
        version="0.1.0",
        display_name=display_name,
        description=f"{display_name} test component",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )


def make_workflow(nodes: list[dict], edges: list[dict], workflow_id: str = "test_flow") -> WorkflowDefinition:
    return WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": workflow_id,
            "name": "Test Flow",
            "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "outputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "nodes": nodes,
            "edges": edges,
        }
    )


def make_text_node(node_id: str, provider: str) -> dict:
    return {
        "id": node_id,
        "type": "text",
        "provider": provider,
        "version": "0.1.0",
        "config": {},
    }


class UpperComponent(BaseComponent):
    metadata = component_metadata(provider="upper", display_name="Upper")

    def execute(self, input, config, context):
        return ComponentResult.succeeded({"text": input["text"].upper()}, usage={"calls": 1})


class SuffixComponent(BaseComponent):
    metadata = component_metadata(provider="suffix", display_name="Suffix")

    def execute(self, input, config, context):
        return ComponentResult.succeeded({"text": f"{input['text']}!"}, usage={"calls": 1})


class FailedComponent(BaseComponent):
    metadata = component_metadata(provider="failed", display_name="Failed")

    def execute(self, input, config, context):
        return ComponentResult.failed(
            ComponentError(
                code="component_failed",
                message="component returned failure",
                type=ErrorType.PROVIDER_ERROR,
            )
        )


class RaisingComponent(BaseComponent):
    metadata = component_metadata(provider="raising", display_name="Raising")

    def execute(self, input, config, context):
        raise RuntimeError("execute exploded")


class ContextComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="text",
        provider="context",
        version="0.1.0",
        display_name="Context",
        description="Return run context",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded(
            {
                "run_id": context.run_id,
                "workflow_id": context.workflow_id,
                "node_id": context.node_id,
                "store_value": context.stores["cache"],
                "secret_value": context.secrets["api_key"],
            }
        )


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


def test_engine_returns_failed_result_when_component_raises():
    registry = ComponentRegistry()
    registry.register(RaisingComponent)
    workflow = make_workflow(
        nodes=[make_text_node("raising", "raising")],
        edges=[
            {"from": "input", "to": "raising", "mapping": {"text": "$.inputs.question"}},
            {"from": "raising", "to": "output", "mapping": {"answer": "$.nodes.raising.outputs.text"}},
        ],
    )

    result = WorkflowEngine(registry=registry).run(workflow, {"question": "hello"})

    assert result.status == "failed"
    assert result.outputs == {}
    assert result.state.nodes["raising"].status == "failed"
    assert result.state.nodes["raising"].outputs == {}
    assert result.state.errors
    assert result.state.errors[0].type == ErrorType.INTERNAL_ERROR
    assert "execute exploded" in result.state.errors[0].message


def test_engine_returns_failed_result_when_node_input_mapping_fails():
    registry = ComponentRegistry()
    registry.register(UpperComponent)
    workflow = make_workflow(
        nodes=[make_text_node("upper", "upper")],
        edges=[
            {"from": "input", "to": "upper", "mapping": {"text": "$.inputs.question"}},
            {"from": "upper", "to": "output", "mapping": {"answer": "$.nodes.upper.outputs.text"}},
        ],
    )

    result = WorkflowEngine(registry=registry).run(workflow, {})

    assert result.status == "failed"
    assert result.outputs == {}
    assert result.state.status == "failed"
    assert result.state.nodes["upper"].status == "failed"
    assert result.state.nodes["upper"].outputs == {}
    assert result.state.errors[0].type == ErrorType.VALIDATION_ERROR
    assert "question" in result.state.errors[0].message


def test_engine_records_failed_component_result():
    registry = ComponentRegistry()
    registry.register(FailedComponent)
    workflow = make_workflow(
        nodes=[make_text_node("failed", "failed")],
        edges=[
            {"from": "input", "to": "failed", "mapping": {"text": "$.inputs.question"}},
            {"from": "failed", "to": "output", "mapping": {"answer": "$.nodes.failed.outputs.text"}},
        ],
    )

    result = WorkflowEngine(registry=registry).run(workflow, {"question": "hello"})

    assert result.status == "failed"
    assert result.outputs == {}
    assert result.state.errors[0].message == "component returned failure"
    assert result.state.nodes["failed"].error == result.state.errors[0]


def test_engine_executes_multi_node_workflow_in_topological_order():
    registry = ComponentRegistry()
    registry.register(UpperComponent)
    registry.register(SuffixComponent)
    workflow = make_workflow(
        nodes=[make_text_node("upper", "upper"), make_text_node("suffix", "suffix")],
        edges=[
            {"from": "input", "to": "upper", "mapping": {"text": "$.inputs.question"}},
            {"from": "upper", "to": "suffix", "mapping": {"text": "$.nodes.upper.outputs.text"}},
            {"from": "suffix", "to": "output", "mapping": {"answer": "$.nodes.suffix.outputs.text"}},
        ],
    )

    result = WorkflowEngine(registry=registry).run(workflow, {"question": "hello"})

    assert result.status == "succeeded"
    assert result.outputs == {"answer": "HELLO!"}
    assert result.state.nodes["upper"].inputs == {"text": "hello"}
    assert result.state.nodes["upper"].outputs == {"text": "HELLO"}
    assert result.state.nodes["suffix"].inputs == {"text": "HELLO"}
    assert result.state.nodes["suffix"].outputs == {"text": "HELLO!"}


def test_engine_returns_failed_result_when_final_output_mapping_fails():
    registry = ComponentRegistry()
    registry.register(UpperComponent)
    workflow = make_workflow(
        nodes=[make_text_node("upper", "upper")],
        edges=[
            {"from": "input", "to": "upper", "mapping": {"text": "$.inputs.question"}},
            {"from": "upper", "to": "output", "mapping": {"answer": "$.nodes.upper.outputs.missing"}},
        ],
    )

    result = WorkflowEngine(registry=registry).run(workflow, {"question": "hello"})

    assert result.status == "failed"
    assert result.outputs == {}
    assert result.state.status == "failed"
    assert result.state.nodes["upper"].status == "succeeded"
    assert result.state.nodes["upper"].outputs == {"text": "HELLO"}
    assert result.state.errors[0].type == ErrorType.VALIDATION_ERROR
    assert "missing" in result.state.errors[0].message


def test_engine_passes_run_context_to_component():
    registry = ComponentRegistry()
    registry.register(ContextComponent)
    workflow = make_workflow(
        workflow_id="context_flow",
        nodes=[make_text_node("context", "context")],
        edges=[
            {"from": "input", "to": "context", "mapping": {"text": "$.inputs.question"}},
            {"from": "context", "to": "output", "mapping": {"run_id": "$.nodes.context.outputs.run_id"}},
        ],
    )

    result = WorkflowEngine(
        registry=registry,
        stores={"cache": "store-hit"},
        secrets={"api_key": "secret-hit"},
    ).run(workflow, {"question": "hello"})

    context_outputs = result.state.nodes["context"].outputs
    assert context_outputs["run_id"] == result.run_id
    assert context_outputs["workflow_id"] == "context_flow"
    assert context_outputs["node_id"] == "context"
    assert context_outputs["store_value"] == "store-hit"
    assert context_outputs["secret_value"] == "secret-hit"
