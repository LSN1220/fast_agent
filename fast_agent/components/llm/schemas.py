LLM_INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "messages": {"type": "array"},
        "model": {"type": "string"},
        "temperature": {"type": "number"},
        "max_tokens": {"type": "integer"},
        "stream": {"type": "boolean"},
        "tools": {"type": "array"},
        "tool_choice": {},
        "response_format": {"type": "object"},
        "provider_options": {"type": "object"},
    },
    "required": ["messages"],
}

LLM_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "message": {"type": "object"},
        "tool_calls": {"type": "array"},
        "finish_reason": {"type": "string"},
        "raw": {"type": "object"},
    },
    "required": ["message"],
}

LLM_CONFIG_SCHEMA = {
    "type": "object",
    "properties": {
        "model": {"type": "string"},
        "base_url": {"type": "string"},
        "api_key": {"type": "string"},
        "default_temperature": {"type": "number"},
        "default_max_tokens": {"type": "integer"},
        "timeout_seconds": {"type": "integer"},
        "provider_options": {"type": "object"},
    },
    "required": ["model", "base_url", "api_key"],
}
