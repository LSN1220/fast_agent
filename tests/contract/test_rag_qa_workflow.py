from pathlib import Path

from fast_agent.components.registry import build_default_registry
from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult
from fast_agent.core.workflow.engine import WorkflowEngine
from fast_agent.core.workflow.models import WorkflowDefinition


class FakeLLMComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="llm",
        provider="fake",
        version="0.1.0",
        display_name="Fake LLM",
        description="Return a deterministic answer",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded(
            output={
                "message": {"role": "assistant", "content": "Fast Agent supports JSON workflows."},
                "tool_calls": [],
                "finish_reason": "stop",
                "raw": {},
            },
            usage={"total_tokens": 5},
        )


def test_rag_qa_workflow_executes_with_fake_llm(tmp_path: Path):
    registry = build_default_registry()
    registry.register(FakeLLMComponent)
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
                    "properties": {
                        "answer": {"type": "string"},
                        "usage": {"type": "object"},
                    },
                    "required": ["answer"],
                }
            },
            "nodes": [
                {
                    "id": "build_prompt",
                    "type": "prompt_template",
                    "provider": "jinja",
                    "version": "0.1.0",
                    "config": {"template": "Question: {{ question }}"},
                },
                {
                    "id": "answer_llm",
                    "type": "llm",
                    "provider": "fake",
                    "version": "0.1.0",
                    "config": {},
                },
            ],
            "edges": [
                {"from": "input", "to": "build_prompt", "mapping": {"question": "$.inputs.question"}},
                {
                    "from": "build_prompt",
                    "to": "answer_llm",
                    "mapping": {"messages": "$.nodes.build_prompt.outputs.messages"},
                },
                {
                    "from": "answer_llm",
                    "to": "output",
                    "mapping": {
                        "answer": "$.nodes.answer_llm.outputs.message.content",
                        "usage": "$.nodes.answer_llm.usage",
                    },
                },
            ],
        }
    )

    result = WorkflowEngine(registry).run(workflow, {"question": "What is supported?"})

    assert result.outputs["answer"] == "Fast Agent supports JSON workflows."
    assert result.outputs["usage"] == {"total_tokens": 5}
