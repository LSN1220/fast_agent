# Fast Agent

Fast Agent is a lightweight JSON-driven Agent Workflow Engine.

V0 runs a local-persistent RAG QA workflow:

```text
input -> rag -> prompt_template -> llm -> output
```

Default local services:

```text
SQLite: workflow, run, knowledge, document, and chunk metadata
Chroma: vector retrieval
EnvSecretStore: API key resolution
```

The canonical workflow format is JSON. See `examples/rag_qa.workflow.json`.
