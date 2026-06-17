RAG_INPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {"type": "string"},
        "knowledge_base_ids": {"type": "array"},
        "top_k": {"type": "integer"},
        "filters": {"type": "object"},
        "retrieval_mode": {"type": "string"},
        "score_threshold": {"type": "number"},
        "rerank": {"type": "object"},
        "include_metadata": {"type": "boolean"},
        "include_content": {"type": "boolean"},
        "provider_options": {"type": "object"},
    },
    "required": ["query"],
}

RAG_OUTPUT_SCHEMA = {
    "type": "object",
    "properties": {
        "query": {"type": "string"},
        "documents": {"type": "array"},
        "citations": {"type": "array"},
    },
    "required": ["query", "documents"],
}

RAG_CONFIG_SCHEMA = {
    "type": "object",
    "properties": {
        "default_knowledge_base_ids": {"type": "array"},
        "default_top_k": {"type": "integer"},
        "default_retrieval_mode": {"type": "string"},
        "default_score_threshold": {"type": "number"},
        "provider_options": {"type": "object"},
    },
}
