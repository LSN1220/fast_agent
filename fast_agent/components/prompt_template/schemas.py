PROMPT_TEMPLATE_INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "question": {"type": "string"},
        "documents": {"type": "array"},
        "variables": {"type": "object"},
    },
    "required": ["question"],
}

PROMPT_TEMPLATE_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "messages": {"type": "array"},
        "rendered": {"type": "string"},
        "variables_used": {"type": "array"},
    },
    "required": ["messages"],
}

PROMPT_TEMPLATE_CONFIG_SCHEMA = {
    "type": "object",
    "properties": {
        "system_prompt": {"type": "string"},
        "template": {"type": "string"},
        "output_format": {"type": "string"},
        "provider_options": {"type": "object"},
    },
    "required": ["template"],
}
