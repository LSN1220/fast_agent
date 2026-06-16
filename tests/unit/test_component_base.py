from fast_agent.core.components.base import (
    BaseComponent,
    ComponentError,
    ComponentMetadata,
    ComponentResult,
    ComponentStatus,
    ErrorType,
)
from fast_agent.core.components.schemas import ChatMessage


class EchoComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="test",
        provider="echo",
        version="0.1.0",
        display_name="Echo",
        description="Echo input for tests",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
        capabilities={},
        examples=[],
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded(output={"echo": input}, usage={"calls": 1})


def test_component_result_success_envelope():
    result = ComponentResult.succeeded(output={"answer": "ok"}, usage={"tokens": 3})

    assert result.status == ComponentStatus.SUCCEEDED
    assert result.output == {"answer": "ok"}
    assert result.error is None
    assert result.usage == {"tokens": 3}


def test_component_result_failure_envelope():
    error = ComponentError(
        code="LLM_TIMEOUT",
        message="Request timed out",
        type=ErrorType.TIMEOUT,
        retryable=True,
        provider="openai_compatible",
    )

    result = ComponentResult.failed(error)

    assert result.status == ComponentStatus.FAILED
    assert result.output is None
    assert result.error == error
    assert result.error.retryable is True


def test_base_component_execute_contract():
    component = EchoComponent()
    result = component.execute({"x": 1}, {}, None)

    assert result.output == {"echo": {"x": 1}}


def test_chat_message_defaults():
    message = ChatMessage(role="user", content="hello")

    assert message.role == "user"
    assert message.content == "hello"
    assert message.metadata == {}
