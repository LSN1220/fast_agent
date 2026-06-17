from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult


class InputComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="input",
        provider="system",
        version="0.1.0",
        display_name="Input",
        description="System input component",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded(input)
