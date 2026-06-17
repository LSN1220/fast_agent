from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult


class OutputComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="output",
        provider="system",
        version="0.1.0",
        display_name="Output",
        description="System output component",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded(input)
