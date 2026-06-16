import pytest

from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult
from fast_agent.core.components.registry import ComponentNotFoundError, ComponentRegistry


class EchoComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="test",
        provider="echo",
        version="0.1.0",
        display_name="Echo",
        description="Echo input",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded({"echo": input})


def test_register_and_resolve_component():
    registry = ComponentRegistry()
    registry.register(EchoComponent)

    component_cls = registry.resolve("test", "echo", "0.1.0")

    assert component_cls is EchoComponent


def test_resolve_missing_component_raises_clear_error():
    registry = ComponentRegistry()

    with pytest.raises(ComponentNotFoundError) as exc:
        registry.resolve("llm", "missing", "0.1.0")

    assert "llm/missing@0.1.0" in str(exc.value)


def test_duplicate_registration_rejected():
    registry = ComponentRegistry()
    registry.register(EchoComponent)

    with pytest.raises(ValueError) as exc:
        registry.register(EchoComponent)

    assert "already registered" in str(exc.value)
