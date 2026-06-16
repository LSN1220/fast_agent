# Lightweight Agent Workflow Platform Design

## Status

Approved for design documentation on 2026-06-16.

## Goal

Build a lightweight, local-persistent, JSON-driven Agent Workflow Engine with extensible component protocols.

V0 focuses on a usable RAG QA workflow:

```text
input -> rag -> prompt_template -> llm -> output
```

The platform reserves protocol space for Agent, Tool, and Memory components, including future ReAct and Plan-and-Execute modes, but V0 does not implement an Agent loop.

## Design Principles

### Lightweight First

V0 intentionally avoids a heavy platform shape. It does not include a visual workflow editor, multi-tenant permissions, distributed task queues, durable checkpointing, complex retry orchestration, or full Agent execution.

The first product shape is a Python SDK and Workflow Engine. FastAPI is a thin HTTP wrapper around that core.

### Rich Component Protocols, Thin Implementations

Component protocols should be expressive enough for future expansion, while V0 implementations stay small.

For example, the RAG protocol includes filters, rerank configuration, citations, metadata, and provider-specific options, but the V0 implementation only needs to support local document ingestion and Chroma retrieval.

### Engine Is Provider-Agnostic

The Workflow Engine does not know LLM, RAG, Agent, Tool, or Memory internals. It only understands:

```text
workflow schema
node type
node provider
node version
node config
edge mapping
component registry
component result
```

Provider-specific behavior lives inside component implementations.

### JSON Is the Canonical Workflow Format

Workflow JSON is the standard runtime, import, and export format. Future UI, YAML, Python DSL, or database storage can exist, but they must convert to the same Workflow JSON schema before execution.

### Extension Paths Are First-Class

The design supports two kinds of extension:

```text
same component type, new provider
new component type
```

Adding a new provider should not require changing the Workflow Engine. Adding a new component type requires defining its protocol first, then registering one or more providers.

## Architecture

```text
FastAPI API Layer
  -> Python SDK / Application Layer
  -> Workflow Engine
  -> Component Registry
  -> Component Interface
  -> Provider Implementations

Store Interfaces
  -> SQLite / Chroma / Env
```

### Layers

```text
api/
  Thin HTTP routes for workflows, runs, and knowledge ingestion.

core/workflow/
  Workflow JSON models, validation, mapping, execution, and run state.

core/components/
  Base component protocol, registry, result, error, and shared schemas.

components/
  Concrete component protocols and provider implementations.

stores/
  Workflow, run, knowledge, vector, and secret store interfaces and implementations.
```

## Workflow JSON

Workflow JSON uses a DAG model:

```text
nodes represent components
edges represent data flow
edge.mapping only selects and renames fields
complex transformations belong in components
```

### Top-Level Shape

```json
{
  "schema_version": "0.1.0",
  "id": "rag_qa",
  "name": "RAG QA",
  "description": "A minimal RAG question answering workflow",
  "inputs": {
    "schema": {
      "type": "object",
      "properties": {
        "question": {
          "type": "string"
        }
      },
      "required": ["question"]
    }
  },
  "outputs": {
    "schema": {
      "type": "object",
      "properties": {
        "answer": {
          "type": "string"
        },
        "citations": {
          "type": "array"
        },
        "usage": {
          "type": "object"
        }
      },
      "required": ["answer"]
    }
  },
  "nodes": [],
  "edges": [],
  "metadata": {
    "tags": ["rag", "v0"],
    "ui": {}
  }
}
```

`inputs.schema` and `outputs.schema` use a JSON Schema subset so they can later feed Pydantic, FastAPI, OpenAPI, validation, and UI form generation.

### Node Shape

```json
{
  "id": "answer_llm",
  "type": "llm",
  "provider": "openai_compatible",
  "version": "0.1.0",
  "name": "Answer LLM",
  "config": {
    "model": "gpt-4.1-mini",
    "temperature": 0.2,
    "max_tokens": 1000
  }
}
```

Fields:

```text
id        Unique node id inside the workflow.
type      Component type, such as rag, llm, prompt_template.
provider  Concrete implementation for that type.
version   Component protocol or provider version.
config    Node-level configuration.
```

### Edge Shape

```json
{
  "from": "input",
  "to": "retrieve_docs",
  "mapping": {
    "query": "$.inputs.question"
  }
}
```

Mapping paths use explicit runtime namespaces:

```text
$.inputs.question
$.nodes.retrieve_docs.outputs.documents
$.nodes.answer_llm.outputs.message.content
```

`edge.mapping` is intentionally limited:

```text
allowed: field selection and renaming
not allowed: computation, template rendering, conditions, loops, array transforms
```

Prompt assembly belongs in `prompt_template`. Later data shaping can be handled by a `transform` component.

## Runtime State

The engine maintains a run state:

```json
{
  "run_id": "run_001",
  "workflow_id": "rag_qa",
  "status": "running",
  "inputs": {
    "question": "What is product A?"
  },
  "nodes": {
    "retrieve_docs": {
      "status": "succeeded",
      "inputs": {},
      "outputs": {},
      "error": null,
      "usage": {},
      "metadata": {}
    }
  },
  "outputs": {},
  "errors": [],
  "metadata": {}
}
```

This makes mapping paths stable and avoids ambiguity between workflow inputs, node outputs, and final outputs.

## Component System

### Component Identity

Each component implementation is identified by:

```text
type + provider + version
```

Examples:

```text
llm.openai_compatible@0.1.0
rag.chroma@0.1.0
prompt_template.jinja@0.1.0
```

### Component Registration

Each registered component exposes metadata:

```json
{
  "type": "llm",
  "provider": "openai_compatible",
  "version": "0.1.0",
  "display_name": "OpenAI Compatible LLM",
  "description": "Chat completion compatible provider",
  "input_schema": {},
  "output_schema": {},
  "config_schema": {},
  "capabilities_schema": {},
  "capabilities": {
    "streaming": true,
    "tool_calling": true,
    "json_mode": true
  },
  "error_codes": [],
  "examples": []
}
```

Workflow JSON does not need to inline full schemas for each node. The ComponentRegistry resolves the matching component and supplies schemas for validation.

### Component Interface

Logical interface:

```text
execute(input, config, context) -> ComponentResult
```

The component only consumes the input provided by the engine. It must not read other node outputs directly.

### ComponentResult

All components return the same result envelope:

```json
{
  "status": "succeeded",
  "output": {},
  "error": null,
  "usage": {},
  "metadata": {
    "provider": "openai_compatible",
    "latency_ms": 1234
  }
}
```

On failure:

```json
{
  "status": "failed",
  "output": null,
  "error": {
    "code": "LLM_TIMEOUT",
    "message": "Request timed out",
    "type": "timeout",
    "retryable": true,
    "details": {},
    "provider": "openai_compatible"
  },
  "usage": {},
  "metadata": {}
}
```

### ComponentError

Common error types:

```text
validation_error
auth_error
timeout
rate_limit
provider_error
internal_error
cancelled
```

Provider-specific error details belong in `details`.

### Config Merge Rules

When the same option appears in multiple places, priority is:

```text
runtime input > node config > provider default
```

Examples:

```text
RAG input top_k overrides node config default_top_k.
LLM input model overrides node config model.
Node config overrides provider default values.
```

### Provider Options

Standard fields should be cross-provider compatible. Provider-specific fields go under:

```json
{
  "provider_options": {}
}
```

This keeps the shared protocol stable while allowing provider-specific capabilities.

## Shared Schemas

### ChatMessage

LLM, PromptTemplate, and Agent components share a chat message shape:

```json
{
  "role": "system",
  "content": "You are a helpful assistant.",
  "name": null,
  "tool_call_id": null,
  "metadata": {}
}
```

V0 uses text content. Future multimodal support can extend `content` to support structured parts.

## V0 Components

V0 implements:

```text
input
output
rag
prompt_template
llm
```

V0 defines protocol only:

```text
agent
tool
memory
```

## RAG Component Protocol

### Input

```json
{
  "query": "User question",
  "knowledge_base_ids": ["default"],
  "top_k": 5,
  "filters": {
    "tags": ["product"],
    "source": "manual"
  },
  "retrieval_mode": "semantic",
  "score_threshold": 0.2,
  "rerank": {
    "enabled": false,
    "provider": null,
    "top_n": 5,
    "provider_options": {}
  },
  "include_metadata": true,
  "include_content": true,
  "provider_options": {}
}
```

### Output

```json
{
  "query": "User question",
  "documents": [
    {
      "id": "chunk_001",
      "content": "Retrieved text chunk",
      "score": 0.86,
      "source": "docs/product.md",
      "metadata": {
        "title": "Product Guide",
        "page": null,
        "tags": ["product"]
      }
    }
  ],
  "citations": [
    {
      "document_id": "chunk_001",
      "source": "docs/product.md",
      "span": {
        "start": null,
        "end": null
      },
      "quote": "Relevant source text",
      "metadata": {}
    }
  ]
}
```

RAG usage belongs in `ComponentResult.usage`, not inside the output payload.

### Config

```json
{
  "default_knowledge_base_ids": ["default"],
  "default_top_k": 5,
  "default_retrieval_mode": "semantic",
  "default_score_threshold": 0.2,
  "vector_store": {
    "provider": "chroma",
    "collection": "default"
  },
  "embedding": {
    "provider": "openai_compatible",
    "model": "text-embedding-3-small"
  },
  "provider_options": {}
}
```

## LLM Component Protocol

### Input

```json
{
  "messages": [
    {
      "role": "system",
      "content": "You are a professional assistant."
    },
    {
      "role": "user",
      "content": "Answer the question."
    }
  ],
  "model": null,
  "temperature": null,
  "max_tokens": null,
  "stream": false,
  "tools": [],
  "tool_choice": "auto",
  "response_format": {
    "type": "text"
  },
  "provider_options": {}
}
```

### Output

```json
{
  "message": {
    "role": "assistant",
    "content": "Final answer"
  },
  "tool_calls": [],
  "finish_reason": "stop",
  "raw": {}
}
```

LLM usage belongs in `ComponentResult.usage`.

### Config

```json
{
  "model": "gpt-4.1-mini",
  "base_url": "${OPENAI_BASE_URL}",
  "api_key": "${OPENAI_API_KEY}",
  "default_temperature": 0.2,
  "default_max_tokens": 1000,
  "timeout_seconds": 60,
  "provider_options": {}
}
```

Secrets are references resolved by SecretStore. API keys should not be written directly into committed workflow files.

## PromptTemplate Component Protocol

### Input

```json
{
  "question": "User question",
  "documents": [],
  "variables": {}
}
```

### Config

```json
{
  "system_prompt": "You are a rigorous knowledge-base QA assistant.",
  "template": "Answer based on the following context:\n{{ documents }}\n\nQuestion: {{ question }}",
  "output_format": "chat_messages",
  "provider_options": {}
}
```

### Output

```json
{
  "messages": [
    {
      "role": "system",
      "content": "You are a rigorous knowledge-base QA assistant."
    },
    {
      "role": "user",
      "content": "Rendered user prompt"
    }
  ],
  "rendered": "Full rendered prompt",
  "variables_used": ["question", "documents"]
}
```

## Agent Protocol Reservation

V0 does not implement Agent execution. It only reserves the protocol.

### Input

```json
{
  "task": "User goal",
  "messages": [],
  "mode": "react",
  "tools": [],
  "max_steps": 8,
  "context": {},
  "provider_options": {}
}
```

### Output

```json
{
  "final_answer": "Final answer",
  "steps": [
    {
      "index": 1,
      "type": "tool_call",
      "summary": "Search knowledge base",
      "action": "search",
      "action_input": {},
      "observation": "Tool result",
      "metadata": {}
    }
  ],
  "status": "completed",
  "metadata": {}
}
```

The standard protocol uses `summary`, not `thought`, to avoid exposing chain-of-thought as a public field.

### Config

```json
{
  "mode": "react",
  "llm_node": "answer_llm",
  "tool_nodes": [],
  "memory_node": null,
  "max_steps": 8,
  "stop_conditions": [],
  "provider_options": {}
}
```

Future modes:

```text
react
plan_and_execute
reflection
multi_agent
```

## Workflow Engine

The engine performs:

```text
1. Load workflow JSON.
2. Validate workflow schema.
3. Validate DAG nodes and edges.
4. Resolve component implementations from ComponentRegistry.
5. Validate node config against config_schema.
6. Validate runtime inputs against workflow inputs schema.
7. Topologically sort the DAG.
8. Build node input from edge.mapping.
9. Validate node input against input_schema.
10. Execute component.
11. Validate ComponentResult.output against output_schema.
12. Store node state.
13. Build final workflow outputs.
14. Validate final outputs against workflow outputs schema.
15. Return RunResult.
```

### DAG Validation

V0 validation rules:

```text
schema_version must be supported.
node ids must be unique.
edge.from and edge.to must reference known nodes.
the graph must be acyclic.
type/provider/version must resolve in ComponentRegistry.
node.config must match the component config_schema.
edge.mapping target fields must not conflict.
output mappings must write only fields declared in outputs.schema.
```

### Error Handling

V0 behavior:

```text
validation failure stops before execution.
node failure fails the workflow run.
downstream dependent nodes are not executed after a failed dependency.
component errors are stored in RunState.
retryable is recorded but complex retry policy is not implemented in V0.
```

## Store Design

V0 uses local persistent storage:

```text
SQLite for workflow, run, knowledge, document, and chunk metadata.
Chroma for vector index and semantic search.
EnvSecretStore for secret resolution.
```

The engine depends on Store interfaces, not concrete implementations.

### WorkflowStore

Responsibilities:

```text
save_workflow
get_workflow
list_workflows
delete_workflow
```

V0 default:

```text
SQLiteWorkflowStore
```

### RunStore

Responsibilities:

```text
create_run
update_node_result
complete_run
fail_run
get_run
```

V0 default:

```text
SQLiteRunStore
```

### KnowledgeStore

Responsibilities:

```text
create_knowledge_base
add_document
list_documents
get_document
delete_document
save_chunk_metadata
```

V0 default:

```text
SQLiteKnowledgeStore
```

### VectorStore

Responsibilities:

```text
upsert_chunks
search
delete_chunks
```

V0 default:

```text
ChromaVectorStore
```

### SecretStore

Responsibilities:

```text
resolve("${OPENAI_API_KEY}")
```

V0 default:

```text
EnvSecretStore
```

## V0 RAG Flow

Document ingestion:

```text
local markdown/txt files
  -> loader
  -> splitter
  -> embedding
  -> SQLite chunk metadata
  -> Chroma vectors
```

Question answering:

```text
question
  -> input
  -> rag retrieves Chroma chunks
  -> prompt_template builds chat messages
  -> llm generates answer
  -> output returns answer, citations, usage
```

## FastAPI API

FastAPI is a thin wrapper around the SDK and engine.

V0 routes:

```text
POST /workflows
GET /workflows/{workflow_id}
POST /workflows/{workflow_id}/runs
GET /runs/{run_id}
POST /knowledge-bases/{kb_id}/documents
```

The API layer should not contain workflow execution logic. It should call application services or the SDK.

## Suggested Directory Structure

```text
fast_agent/
  __init__.py

  api/
    __init__.py
    main.py
    routes/
      workflows.py
      runs.py
      knowledge.py

  core/
    workflow/
      __init__.py
      models.py
      validator.py
      engine.py
      mapping.py
      state.py

    components/
      __init__.py
      base.py
      registry.py
      schemas.py

    runtime/
      __init__.py
      context.py
      errors.py
      tracing.py

  components/
    input/
      component.py
    output/
      component.py
    rag/
      base.py
      chroma.py
      schemas.py
    prompt_template/
      jinja.py
      schemas.py
    llm/
      base.py
      openai_compatible.py
      schemas.py
    agent/
      schemas.py
    tool/
      schemas.py
    memory/
      schemas.py

  stores/
    __init__.py
    workflows.py
    runs.py
    knowledge.py
    vectors.py
    secrets.py

  knowledge/
    loader.py
    splitter.py
    embeddings.py

  examples/
    rag_qa.workflow.json
    knowledge/
      product.md

  tests/
    unit/
    contract/
```

## V0 Scope

### In Scope

```text
Workflow JSON schema.
DAG validation and execution.
ComponentRegistry.
ComponentResult and ComponentError.
input, output, rag, prompt_template, llm components.
Agent, Tool, Memory protocol reservations.
SQLiteWorkflowStore.
SQLiteRunStore.
SQLiteKnowledgeStore.
ChromaVectorStore.
EnvSecretStore.
Local markdown/txt ingestion.
Text splitting.
Embedding abstraction.
OpenAI-compatible LLM provider.
FastAPI thin wrapper.
Example RAG QA workflow.
```

### Out of Scope

```text
Visual workflow editor.
Multi-tenant users and permissions.
Distributed queues.
PostgreSQL, Redis, S3, MinIO.
Conditional branches.
Loops and Agent execution.
Parallel join strategies.
Checkpoint and resume.
Human-in-the-loop.
Complex retry policies.
Complex expression language.
Component marketplace or plugin hot loading.
Full ReAct implementation.
Full Plan-and-Execute implementation.
```

## Success Criteria

V0 is successful when:

```text
1. A RAG QA workflow can be represented by one JSON file.
2. Local markdown/txt documents can be imported into a knowledge base.
3. Document and chunk metadata are stored in SQLite.
4. Embeddings and retrieval data are stored in Chroma.
5. A user question executes input -> rag -> prompt_template -> llm -> output.
6. The final result includes answer, citations, and usage.
7. Run records can be queried from SQLite.
8. Adding a new LLM provider does not require modifying Workflow Engine.
9. Adding a new RAG provider does not require modifying Workflow Engine.
```

## Implementation Order

Recommended build order:

```text
1. core.components.base
2. core.components.registry
3. core.workflow.models
4. core.workflow.validator
5. core.workflow.mapping
6. core.workflow.state
7. core.workflow.engine
8. stores secrets/workflows/runs/knowledge/vectors
9. input and output components
10. prompt_template component
11. rag chroma component
12. llm openai_compatible component
13. knowledge loader/splitter/embedding path
14. example rag_qa.workflow.json
15. FastAPI thin routes
16. focused unit and contract tests
```

## Review Notes

The design intentionally favors clear boundaries over maximum feature count. V0 should feel useful, not large. SQLite and Chroma make the first version persistent enough for real local usage while preserving replacement paths for PostgreSQL, Qdrant, Milvus, object storage, and managed secret stores later.
