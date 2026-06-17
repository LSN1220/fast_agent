from fast_agent.components.input import InputComponent
from fast_agent.components.llm import OpenAICompatibleLLMComponent
from fast_agent.components.output import OutputComponent
from fast_agent.components.prompt_template import JinjaPromptTemplateComponent
from fast_agent.components.rag import ChromaRagComponent
from fast_agent.core.components.registry import ComponentRegistry


def build_default_registry() -> ComponentRegistry:
    registry = ComponentRegistry()
    registry.register(InputComponent)
    registry.register(OutputComponent)
    registry.register(JinjaPromptTemplateComponent)
    registry.register(ChromaRagComponent)
    registry.register(OpenAICompatibleLLMComponent)
    return registry
