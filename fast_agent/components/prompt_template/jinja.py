from __future__ import annotations

from jinja2 import Environment, Template, meta

from fast_agent.components.prompt_template.schemas import (
    PROMPT_TEMPLATE_CONFIG_SCHEMA,
    PROMPT_TEMPLATE_INPUT_SCHEMA,
    PROMPT_TEMPLATE_OUTPUT_SCHEMA,
)
from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult


class JinjaPromptTemplateComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="prompt_template",
        provider="jinja",
        version="0.1.0",
        display_name="Jinja Prompt Template",
        description="Render Jinja templates into chat messages",
        input_schema=PROMPT_TEMPLATE_INPUT_SCHEMA,
        output_schema=PROMPT_TEMPLATE_OUTPUT_SCHEMA,
        config_schema=PROMPT_TEMPLATE_CONFIG_SCHEMA,
    )

    def execute(self, input, config, context):
        variables = dict(input.get("variables", {}))
        # 顶层 input 覆盖 variables，方便 workflow edge 直接映射 question/documents 等常用字段。
        variables.update({key: value for key, value in input.items() if key != "variables"})
        template = Template(config["template"])
        rendered = template.render(**variables)
        messages = []
        if config.get("system_prompt"):
            messages.append({"role": "system", "content": config["system_prompt"]})
        messages.append({"role": "user", "content": rendered})
        return ComponentResult.succeeded(
            output={
                "messages": messages,
                "rendered": rendered,
                "variables_used": sorted(_variables_used(config["template"])),
            }
        )


def _variables_used(template: str) -> set[str]:
    # 使用 Jinja AST 而不是正则，才能正确识别 for/if 等模板块中的外部变量。
    environment = Environment()
    parsed_template = environment.parse(template)
    return meta.find_undeclared_variables(parsed_template)
