# Lightweight Agent Workflow Platform V0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the V0 backend for a local-persistent, JSON-driven, component-extensible Agent Workflow Engine that can run a RAG QA workflow.

**Architecture:** Implement the Workflow Engine as the core SDK layer, keep FastAPI as a thin wrapper, and isolate LLM/RAG/prompt behavior behind registered components. Use SQLite for workflow/run/knowledge metadata, Chroma for vector retrieval, and environment variables for secret resolution.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic v2, pytest, sqlite3, chromadb, httpx, jinja2, uv.

---

## Scope Check

The approved design covers several subsystems, but they form one vertical V0 slice: a JSON workflow runs `input -> rag -> prompt_template -> llm -> output` with local persistence. This plan keeps that as one cohesive implementation plan and orders tasks so each stage is testable.

Out of scope for this plan: visual editor, multi-user auth, queues, PostgreSQL, Redis, object storage, full Agent loop, branching, parallel joins, checkpoint/resume, and plugin marketplace.

## File Structure

Create the following project structure:

```text
pyproject.toml
README.md

fast_agent/
  __init__.py
  api/
    __init__.py
    main.py
    routes/
      __init__.py
      workflows.py
      runs.py
      knowledge.py
  core/
    __init__.py
    components/
      __init__.py
      base.py
      registry.py
      schemas.py
    runtime/
      __init__.py
      context.py
    workflow/
      __init__.py
      engine.py
      mapping.py
      models.py
      state.py
      validator.py
  components/
    __init__.py
    input/
      __init__.py
      component.py
    output/
      __init__.py
      component.py
    prompt_template/
      __init__.py
      jinja.py
      schemas.py
    rag/
      __init__.py
      chroma.py
      schemas.py
    llm/
      __init__.py
      openai_compatible.py
      schemas.py
    agent/
      __init__.py
      schemas.py
    tool/
      __init__.py
      schemas.py
    memory/
      __init__.py
      schemas.py
  knowledge/
    __init__.py
    embeddings.py
    loader.py
    splitter.py
  stores/
    __init__.py
    knowledge.py
    runs.py
    secrets.py
    vectors.py
    workflows.py

examples/
  rag_qa.workflow.json
  knowledge/
    product.md

tests/
  conftest.py
  unit/
    test_component_base.py
    test_component_registry.py
    test_workflow_mapping.py
    test_workflow_models.py
    test_workflow_validator.py
    test_workflow_engine.py
    test_sqlite_stores.py
    test_knowledge_pipeline.py
    test_prompt_template_component.py
    test_rag_component.py
    test_llm_component.py
  contract/
    test_rag_qa_workflow.py
    test_api_workflow_run.py
```

File responsibilities:

```text
core/components/base.py       Component protocol, result envelope, error model.
core/components/registry.py   Register and resolve type/provider/version components.
core/components/schemas.py    Shared schemas such as ChatMessage.
core/workflow/models.py       Workflow JSON models.
core/workflow/mapping.py      Runtime JSON-path subset resolver.
core/workflow/validator.py    DAG, schema, component, and mapping validation.
core/workflow/state.py        RunState, NodeState, RunResult.
core/workflow/engine.py       Workflow execution orchestration.
stores/*.py                   Store interfaces and SQLite/Chroma/env implementations.
components/*                  Concrete component providers.
knowledge/*                   Loader, splitter, and embedding abstractions.
api/*                         Thin FastAPI routes.
```

## Task 1: Project Scaffold

**Files:**
- Create: `pyproject.toml`
- Create: `README.md`
- Create: `fast_agent/__init__.py`
- Create: `tests/conftest.py`

- [ ] **Step 1: Write the failing import test**

Create `tests/conftest.py`:

```python
import pytest


@pytest.fixture
def sample_question() -> str:
    return "What does the product support?"
```

Create `tests/unit/test_component_base.py` with this initial smoke test:

```python
from fast_agent import __version__


def test_package_exposes_version():
    assert __version__ == "0.1.0"
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```bash
uv run pytest tests/unit/test_component_base.py -v
```

Expected: FAIL with `ModuleNotFoundError: No module named 'fast_agent'` or missing project configuration.

- [ ] **Step 3: Create project metadata**

Create `pyproject.toml`:

```toml
[project]
name = "fast-agent"
version = "0.1.0"
description = "Lightweight JSON-driven Agent Workflow Engine"
requires-python = ">=3.11"
dependencies = [
  "chromadb>=0.5.0",
  "fastapi>=0.111.0",
  "httpx>=0.27.0",
  "jinja2>=3.1.0",
  "pydantic>=2.7.0",
  "uvicorn>=0.30.0"
]

[project.optional-dependencies]
dev = [
  "pytest>=8.2.0",
  "pytest-asyncio>=0.23.0"
]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
asyncio_mode = "auto"

[tool.ruff]
line-length = 100
target-version = "py311"
```

Create `fast_agent/__init__.py`:

```python
__version__ = "0.1.0"
```

Create `README.md`:

```markdown
# Fast Agent

Fast Agent is a lightweight JSON-driven Agent Workflow Engine.

V0 runs a local-persistent RAG QA workflow backed by SQLite and Chroma.
```

- [ ] **Step 4: Run the test to verify it passes**

Run:

```bash
uv sync --extra dev
uv run pytest tests/unit/test_component_base.py -v
```

Expected: PASS for `test_package_exposes_version`.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml README.md fast_agent/__init__.py tests/conftest.py tests/unit/test_component_base.py
git commit -m "chore: scaffold python project"
```

## Task 2: Component Base Protocol

**Files:**
- Create: `fast_agent/core/__init__.py`
- Create: `fast_agent/core/components/__init__.py`
- Create: `fast_agent/core/components/base.py`
- Create: `fast_agent/core/components/schemas.py`
- Modify: `tests/unit/test_component_base.py`

- [ ] **Step 1: Expand the failing tests**

Replace `tests/unit/test_component_base.py`:

```python
from fast_agent.core.components.base import (
    BaseComponent,
    ComponentError,
    ComponentMetadata,
    ComponentResult,
    ComponentStatus,
    ErrorType,
)
from fast_agent.core.components.schemas import ChatMessage


class EchoComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="test",
        provider="echo",
        version="0.1.0",
        display_name="Echo",
        description="Echo input for tests",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
        capabilities={},
        examples=[],
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded(output={"echo": input}, usage={"calls": 1})


def test_component_result_success_envelope():
    result = ComponentResult.succeeded(output={"answer": "ok"}, usage={"tokens": 3})

    assert result.status == ComponentStatus.SUCCEEDED
    assert result.output == {"answer": "ok"}
    assert result.error is None
    assert result.usage == {"tokens": 3}


def test_component_result_failure_envelope():
    error = ComponentError(
        code="LLM_TIMEOUT",
        message="Request timed out",
        type=ErrorType.TIMEOUT,
        retryable=True,
        provider="openai_compatible",
    )

    result = ComponentResult.failed(error)

    assert result.status == ComponentStatus.FAILED
    assert result.output is None
    assert result.error == error
    assert result.error.retryable is True


def test_base_component_execute_contract():
    component = EchoComponent()
    result = component.execute({"x": 1}, {}, None)

    assert result.output == {"echo": {"x": 1}}


def test_chat_message_defaults():
    message = ChatMessage(role="user", content="hello")

    assert message.role == "user"
    assert message.content == "hello"
    assert message.metadata == {}
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_component_base.py -v
```

Expected: FAIL because `fast_agent.core.components.base` does not exist.

- [ ] **Step 3: Implement component base models**

Create `fast_agent/core/__init__.py`:

```python
```

Create `fast_agent/core/components/__init__.py`:

```python
from fast_agent.core.components.base import (
    BaseComponent,
    ComponentError,
    ComponentMetadata,
    ComponentResult,
    ComponentStatus,
    ErrorType,
)

__all__ = [
    "BaseComponent",
    "ComponentError",
    "ComponentMetadata",
    "ComponentResult",
    "ComponentStatus",
    "ErrorType",
]
```

Create `fast_agent/core/components/base.py`:

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from enum import StrEnum
from typing import Any, ClassVar

from pydantic import BaseModel, Field


class ComponentStatus(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class ErrorType(StrEnum):
    VALIDATION_ERROR = "validation_error"
    AUTH_ERROR = "auth_error"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    PROVIDER_ERROR = "provider_error"
    INTERNAL_ERROR = "internal_error"
    CANCELLED = "cancelled"


class ComponentError(BaseModel):
    code: str
    message: str
    type: ErrorType
    retryable: bool = False
    details: dict[str, Any] = Field(default_factory=dict)
    provider: str | None = None


class ComponentResult(BaseModel):
    status: ComponentStatus
    output: dict[str, Any] | None = None
    error: ComponentError | None = None
    usage: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def succeeded(
        cls,
        output: dict[str, Any],
        usage: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> "ComponentResult":
        return cls(
            status=ComponentStatus.SUCCEEDED,
            output=output,
            usage=usage or {},
            metadata=metadata or {},
        )

    @classmethod
    def failed(
        cls,
        error: ComponentError,
        usage: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> "ComponentResult":
        return cls(
            status=ComponentStatus.FAILED,
            output=None,
            error=error,
            usage=usage or {},
            metadata=metadata or {},
        )


class ComponentMetadata(BaseModel):
    type: str
    provider: str
    version: str
    display_name: str
    description: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    config_schema: dict[str, Any]
    capabilities_schema: dict[str, Any] = Field(default_factory=dict)
    capabilities: dict[str, Any] = Field(default_factory=dict)
    error_codes: list[str] = Field(default_factory=list)
    examples: list[dict[str, Any]] = Field(default_factory=list)


class BaseComponent(ABC):
    metadata: ClassVar[ComponentMetadata]

    @abstractmethod
    def execute(
        self,
        input: dict[str, Any],
        config: dict[str, Any],
        context: Any,
    ) -> ComponentResult:
        raise NotImplementedError
```

Create `fast_agent/core/components/schemas.py`:

```python
from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: str
    name: str | None = None
    tool_call_id: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```bash
uv run pytest tests/unit/test_component_base.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/core tests/unit/test_component_base.py
git commit -m "feat: add component base protocol"
```

## Task 3: Component Registry

**Files:**
- Create: `fast_agent/core/components/registry.py`
- Create: `tests/unit/test_component_registry.py`

- [ ] **Step 1: Write the failing registry tests**

Create `tests/unit/test_component_registry.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_component_registry.py -v
```

Expected: FAIL because `registry.py` does not exist.

- [ ] **Step 3: Implement the registry**

Create `fast_agent/core/components/registry.py`:

```python
from __future__ import annotations

from fast_agent.core.components.base import BaseComponent, ComponentMetadata


class ComponentNotFoundError(LookupError):
    pass


class ComponentRegistry:
    def __init__(self) -> None:
        self._components: dict[tuple[str, str, str], type[BaseComponent]] = {}

    def register(self, component_cls: type[BaseComponent]) -> None:
        metadata = component_cls.metadata
        key = self._key(metadata.type, metadata.provider, metadata.version)
        if key in self._components:
            raise ValueError(
                f"Component {metadata.type}/{metadata.provider}@{metadata.version} already registered"
            )
        self._components[key] = component_cls

    def resolve(self, type: str, provider: str, version: str) -> type[BaseComponent]:
        key = self._key(type, provider, version)
        try:
            return self._components[key]
        except KeyError as exc:
            raise ComponentNotFoundError(
                f"Component {type}/{provider}@{version} is not registered"
            ) from exc

    def metadata(self) -> list[ComponentMetadata]:
        return [component.metadata for component in self._components.values()]

    @staticmethod
    def _key(type: str, provider: str, version: str) -> tuple[str, str, str]:
        return (type, provider, version)
```

- [ ] **Step 4: Run registry and component tests**

Run:

```bash
uv run pytest tests/unit/test_component_base.py tests/unit/test_component_registry.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/core/components/registry.py tests/unit/test_component_registry.py
git commit -m "feat: add component registry"
```

## Task 4: Workflow Models

**Files:**
- Create: `fast_agent/core/workflow/__init__.py`
- Create: `fast_agent/core/workflow/models.py`
- Create: `tests/unit/test_workflow_models.py`

- [ ] **Step 1: Write failing model tests**

Create `tests/unit/test_workflow_models.py`:

```python
import pytest
from pydantic import ValidationError

from fast_agent.core.workflow.models import Edge, Node, WorkflowDefinition


def test_workflow_definition_parses_minimal_rag_shape():
    workflow = WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "rag_qa",
            "name": "RAG QA",
            "inputs": {
                "schema": {
                    "type": "object",
                    "properties": {"question": {"type": "string"}},
                    "required": ["question"],
                }
            },
            "outputs": {
                "schema": {
                    "type": "object",
                    "properties": {"answer": {"type": "string"}},
                    "required": ["answer"],
                }
            },
            "nodes": [
                {
                    "id": "retrieve_docs",
                    "type": "rag",
                    "provider": "chroma",
                    "version": "0.1.0",
                    "config": {},
                }
            ],
            "edges": [
                {
                    "from": "input",
                    "to": "retrieve_docs",
                    "mapping": {"query": "$.inputs.question"},
                }
            ],
        }
    )

    assert workflow.id == "rag_qa"
    assert workflow.nodes[0].type == "rag"
    assert workflow.edges[0].mapping == {"query": "$.inputs.question"}


def test_node_requires_type_provider_version_for_non_system_nodes():
    with pytest.raises(ValidationError):
        Node.model_validate({"id": "bad", "type": "llm", "provider": "openai_compatible"})


def test_edge_rejects_empty_mapping():
    with pytest.raises(ValidationError):
        Edge.model_validate({"from": "a", "to": "b", "mapping": {}})
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_workflow_models.py -v
```

Expected: FAIL because workflow models do not exist.

- [ ] **Step 3: Implement workflow models**

Create `fast_agent/core/workflow/__init__.py`:

```python
from fast_agent.core.workflow.models import Edge, Node, WorkflowDefinition

__all__ = ["Edge", "Node", "WorkflowDefinition"]
```

Create `fast_agent/core/workflow/models.py`:

```python
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator


class SchemaBlock(BaseModel):
    schema: dict[str, Any]


class Node(BaseModel):
    id: str
    type: str
    provider: str | None = None
    version: str | None = None
    name: str | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_provider_version_for_non_system_nodes(self) -> "Node":
        if self.type not in {"input", "output"}:
            if not self.provider or not self.version:
                raise ValueError("provider and version are required for non-system nodes")
        return self


class Edge(BaseModel):
    from_: str = Field(alias="from")
    to: str
    mapping: dict[str, str]

    @field_validator("mapping")
    @classmethod
    def mapping_must_not_be_empty(cls, value: dict[str, str]) -> dict[str, str]:
        if not value:
            raise ValueError("edge mapping must not be empty")
        return value


class WorkflowDefinition(BaseModel):
    schema_version: str
    id: str
    name: str
    description: str | None = None
    inputs: SchemaBlock
    outputs: SchemaBlock
    nodes: list[Node]
    edges: list[Edge]
    metadata: dict[str, Any] = Field(default_factory=dict)
```

- [ ] **Step 4: Run model tests**

Run:

```bash
uv run pytest tests/unit/test_workflow_models.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/core/workflow tests/unit/test_workflow_models.py
git commit -m "feat: add workflow definition models"
```

## Task 5: Mapping Resolver

**Files:**
- Create: `fast_agent/core/workflow/mapping.py`
- Create: `tests/unit/test_workflow_mapping.py`

- [ ] **Step 1: Write failing mapping tests**

Create `tests/unit/test_workflow_mapping.py`:

```python
import pytest

from fast_agent.core.workflow.mapping import MappingResolutionError, resolve_mapping, resolve_path


def test_resolve_path_reads_nested_runtime_state():
    state = {
        "inputs": {"question": "What is X?"},
        "nodes": {"rag": {"outputs": {"documents": [1, 2]}}},
    }

    assert resolve_path("$.inputs.question", state) == "What is X?"
    assert resolve_path("$.nodes.rag.outputs.documents", state) == [1, 2]


def test_resolve_path_rejects_non_runtime_paths():
    with pytest.raises(MappingResolutionError):
        resolve_path("inputs.question", {"inputs": {"question": "x"}})


def test_resolve_mapping_builds_node_input():
    state = {"inputs": {"question": "What is X?"}}
    mapping = {"query": "$.inputs.question"}

    assert resolve_mapping(mapping, state) == {"query": "What is X?"}


def test_missing_path_raises_clear_error():
    with pytest.raises(MappingResolutionError) as exc:
        resolve_path("$.inputs.missing", {"inputs": {}})

    assert "$.inputs.missing" in str(exc.value)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_workflow_mapping.py -v
```

Expected: FAIL because `mapping.py` does not exist.

- [ ] **Step 3: Implement mapping resolver**

Create `fast_agent/core/workflow/mapping.py`:

```python
from __future__ import annotations

from typing import Any


class MappingResolutionError(ValueError):
    pass


def resolve_path(path: str, state: dict[str, Any]) -> Any:
    if not path.startswith("$."):
        raise MappingResolutionError(f"Mapping path must start with '$.': {path}")

    current: Any = state
    for part in path[2:].split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
            continue
        raise MappingResolutionError(f"Could not resolve mapping path: {path}")
    return current


def resolve_mapping(mapping: dict[str, str], state: dict[str, Any]) -> dict[str, Any]:
    return {target: resolve_path(source, state) for target, source in mapping.items()}
```

- [ ] **Step 4: Run mapping tests**

Run:

```bash
uv run pytest tests/unit/test_workflow_mapping.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/core/workflow/mapping.py tests/unit/test_workflow_mapping.py
git commit -m "feat: add workflow mapping resolver"
```

## Task 6: Workflow Validator

**Files:**
- Create: `fast_agent/core/workflow/validator.py`
- Create: `tests/unit/test_workflow_validator.py`

- [ ] **Step 1: Write failing validator tests**

Create `tests/unit/test_workflow_validator.py`:

```python
import pytest

from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult
from fast_agent.core.components.registry import ComponentRegistry
from fast_agent.core.workflow.models import WorkflowDefinition
from fast_agent.core.workflow.validator import WorkflowValidationError, validate_workflow


class RagComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="rag",
        provider="chroma",
        version="0.1.0",
        display_name="Chroma RAG",
        description="Test RAG",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded({})


def make_registry():
    registry = ComponentRegistry()
    registry.register(RagComponent)
    return registry


def make_workflow(edges=None):
    return WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "rag_qa",
            "name": "RAG QA",
            "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "outputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "nodes": [
                {
                    "id": "retrieve_docs",
                    "type": "rag",
                    "provider": "chroma",
                    "version": "0.1.0",
                    "config": {},
                }
            ],
            "edges": edges
            or [
                {
                    "from": "input",
                    "to": "retrieve_docs",
                    "mapping": {"query": "$.inputs.question"},
                }
            ],
        }
    )


def test_valid_workflow_passes_validation():
    validate_workflow(make_workflow(), make_registry())


def test_duplicate_node_ids_rejected():
    workflow = make_workflow()
    workflow.nodes.append(workflow.nodes[0])

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "Duplicate node id" in str(exc.value)


def test_cycle_rejected():
    workflow = make_workflow(
        [
            {"from": "input", "to": "retrieve_docs", "mapping": {"query": "$.inputs.question"}},
            {"from": "retrieve_docs", "to": "retrieve_docs", "mapping": {"query": "$.inputs.question"}},
        ]
    )

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, make_registry())

    assert "cycle" in str(exc.value).lower()


def test_unregistered_component_rejected():
    workflow = make_workflow()

    with pytest.raises(WorkflowValidationError) as exc:
        validate_workflow(workflow, ComponentRegistry())

    assert "not registered" in str(exc.value)
```

- [ ] **Step 2: Run validator tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_workflow_validator.py -v
```

Expected: FAIL because `validator.py` does not exist.

- [ ] **Step 3: Implement validator**

Create `fast_agent/core/workflow/validator.py`:

```python
from __future__ import annotations

from fast_agent.core.components.registry import ComponentNotFoundError, ComponentRegistry
from fast_agent.core.workflow.models import WorkflowDefinition


class WorkflowValidationError(ValueError):
    pass


SYSTEM_NODE_IDS = {"input", "output"}


def validate_workflow(workflow: WorkflowDefinition, registry: ComponentRegistry) -> None:
    node_ids = [node.id for node in workflow.nodes]
    all_ids = set(node_ids) | SYSTEM_NODE_IDS

    if len(node_ids) != len(set(node_ids)):
        raise WorkflowValidationError("Duplicate node id found")

    for node in workflow.nodes:
        if node.type in {"input", "output"}:
            continue
        try:
            registry.resolve(node.type, node.provider or "", node.version or "")
        except ComponentNotFoundError as exc:
            raise WorkflowValidationError(str(exc)) from exc

    adjacency: dict[str, list[str]] = {node_id: [] for node_id in all_ids}
    for edge in workflow.edges:
        if edge.from_ not in all_ids:
            raise WorkflowValidationError(f"Unknown edge source: {edge.from_}")
        if edge.to not in all_ids:
            raise WorkflowValidationError(f"Unknown edge target: {edge.to}")
        if len(edge.mapping) != len(set(edge.mapping)):
            raise WorkflowValidationError("Duplicate mapping target found")
        adjacency.setdefault(edge.from_, []).append(edge.to)

    _assert_acyclic(adjacency)


def _assert_acyclic(adjacency: dict[str, list[str]]) -> None:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node_id: str) -> None:
        if node_id in visiting:
            raise WorkflowValidationError("Workflow graph contains a cycle")
        if node_id in visited:
            return
        visiting.add(node_id)
        for child in adjacency.get(node_id, []):
            visit(child)
        visiting.remove(node_id)
        visited.add(node_id)

    for node_id in list(adjacency):
        visit(node_id)
```

- [ ] **Step 4: Run validator tests**

Run:

```bash
uv run pytest tests/unit/test_workflow_validator.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/core/workflow/validator.py tests/unit/test_workflow_validator.py
git commit -m "feat: add workflow validator"
```

## Task 7: Run State and Workflow Engine

**Files:**
- Create: `fast_agent/core/runtime/__init__.py`
- Create: `fast_agent/core/runtime/context.py`
- Create: `fast_agent/core/workflow/state.py`
- Create: `fast_agent/core/workflow/engine.py`
- Create: `tests/unit/test_workflow_engine.py`

- [ ] **Step 1: Write failing engine tests**

Create `tests/unit/test_workflow_engine.py`:

```python
from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult
from fast_agent.core.components.registry import ComponentRegistry
from fast_agent.core.workflow.engine import WorkflowEngine
from fast_agent.core.workflow.models import WorkflowDefinition


class UpperComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="text",
        provider="upper",
        version="0.1.0",
        display_name="Upper",
        description="Uppercase text",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded({"text": input["text"].upper()}, usage={"calls": 1})


def test_engine_executes_single_node_workflow():
    registry = ComponentRegistry()
    registry.register(UpperComponent)
    workflow = WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "upper_flow",
            "name": "Upper Flow",
            "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "outputs": {
                "schema": {
                    "type": "object",
                    "properties": {"answer": {"type": "string"}},
                    "required": ["answer"],
                }
            },
            "nodes": [
                {
                    "id": "upper",
                    "type": "text",
                    "provider": "upper",
                    "version": "0.1.0",
                    "config": {},
                }
            ],
            "edges": [
                {"from": "input", "to": "upper", "mapping": {"text": "$.inputs.question"}},
                {"from": "upper", "to": "output", "mapping": {"answer": "$.nodes.upper.outputs.text"}},
            ],
        }
    )

    result = WorkflowEngine(registry=registry).run(workflow, {"question": "hello"})

    assert result.status == "succeeded"
    assert result.outputs == {"answer": "HELLO"}
    assert result.state.nodes["upper"].usage == {"calls": 1}
```

- [ ] **Step 2: Run engine tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_workflow_engine.py -v
```

Expected: FAIL because `WorkflowEngine` does not exist.

- [ ] **Step 3: Implement run context and state**

Create `fast_agent/core/runtime/__init__.py`:

```python
from fast_agent.core.runtime.context import RunContext

__all__ = ["RunContext"]
```

Create `fast_agent/core/runtime/context.py`:

```python
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RunContext(BaseModel):
    run_id: str
    workflow_id: str
    node_id: str | None = None
    stores: dict[str, Any] = Field(default_factory=dict)
    secrets: Any = None
    metadata: dict[str, Any] = Field(default_factory=dict)
```

Create `fast_agent/core/workflow/state.py`:

```python
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from fast_agent.core.components.base import ComponentError


class NodeState(BaseModel):
    status: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    error: ComponentError | None = None
    usage: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RunState(BaseModel):
    run_id: str
    workflow_id: str
    status: str
    inputs: dict[str, Any]
    nodes: dict[str, NodeState] = Field(default_factory=dict)
    outputs: dict[str, Any] = Field(default_factory=dict)
    errors: list[ComponentError] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def as_mapping_state(self) -> dict[str, Any]:
        return {
            "inputs": self.inputs,
            "nodes": {
                node_id: {
                    "status": node.status,
                    "inputs": node.inputs,
                    "outputs": node.outputs,
                    "error": node.error.model_dump() if node.error else None,
                    "usage": node.usage,
                    "metadata": node.metadata,
                }
                for node_id, node in self.nodes.items()
            },
            "outputs": self.outputs,
            "metadata": self.metadata,
        }


class RunResult(BaseModel):
    run_id: str
    workflow_id: str
    status: str
    outputs: dict[str, Any]
    state: RunState
```

- [ ] **Step 4: Implement workflow engine**

Create `fast_agent/core/workflow/engine.py`:

```python
from __future__ import annotations

from collections import defaultdict, deque
from uuid import uuid4

from fast_agent.core.components.base import ComponentStatus
from fast_agent.core.components.registry import ComponentRegistry
from fast_agent.core.runtime.context import RunContext
from fast_agent.core.workflow.mapping import resolve_mapping
from fast_agent.core.workflow.models import Edge, WorkflowDefinition
from fast_agent.core.workflow.state import NodeState, RunResult, RunState
from fast_agent.core.workflow.validator import validate_workflow


class WorkflowEngine:
    def __init__(self, registry: ComponentRegistry, stores: dict | None = None, secrets=None) -> None:
        self.registry = registry
        self.stores = stores or {}
        self.secrets = secrets

    def run(self, workflow: WorkflowDefinition, inputs: dict) -> RunResult:
        validate_workflow(workflow, self.registry)
        run_id = f"run_{uuid4().hex}"
        state = RunState(
            run_id=run_id,
            workflow_id=workflow.id,
            status="running",
            inputs=inputs,
        )

        edges_by_target = self._edges_by_target(workflow.edges)
        output_edges = [edge for edge in workflow.edges if edge.to == "output"]

        for node in self._topological_nodes(workflow):
            node_input = {}
            for edge in edges_by_target.get(node.id, []):
                node_input.update(resolve_mapping(edge.mapping, state.as_mapping_state()))

            component_cls = self.registry.resolve(node.type, node.provider or "", node.version or "")
            component = component_cls()
            context = RunContext(
                run_id=run_id,
                workflow_id=workflow.id,
                node_id=node.id,
                stores=self.stores,
                secrets=self.secrets,
            )
            result = component.execute(node_input, node.config, context)
            state.nodes[node.id] = NodeState(
                status=result.status,
                inputs=node_input,
                outputs=result.output or {},
                error=result.error,
                usage=result.usage,
                metadata=result.metadata,
            )

            if result.status == ComponentStatus.FAILED:
                state.status = "failed"
                if result.error:
                    state.errors.append(result.error)
                return RunResult(
                    run_id=run_id,
                    workflow_id=workflow.id,
                    status=state.status,
                    outputs={},
                    state=state,
                )

        outputs = {}
        for edge in output_edges:
            outputs.update(resolve_mapping(edge.mapping, state.as_mapping_state()))
        state.outputs = outputs
        state.status = "succeeded"
        return RunResult(run_id=run_id, workflow_id=workflow.id, status="succeeded", outputs=outputs, state=state)

    @staticmethod
    def _edges_by_target(edges: list[Edge]) -> dict[str, list[Edge]]:
        grouped: dict[str, list[Edge]] = defaultdict(list)
        for edge in edges:
            grouped[edge.to].append(edge)
        return grouped

    @staticmethod
    def _topological_nodes(workflow: WorkflowDefinition):
        node_by_id = {node.id: node for node in workflow.nodes}
        indegree = {node.id: 0 for node in workflow.nodes}
        children: dict[str, list[str]] = defaultdict(list)
        for edge in workflow.edges:
            if edge.to in indegree and edge.from_ in node_by_id:
                indegree[edge.to] += 1
            if edge.from_ in node_by_id and edge.to in node_by_id:
                children[edge.from_].append(edge.to)

        queue = deque([node_id for node_id, count in indegree.items() if count == 0])
        ordered = []
        while queue:
            node_id = queue.popleft()
            ordered.append(node_by_id[node_id])
            for child in children[node_id]:
                indegree[child] -= 1
                if indegree[child] == 0:
                    queue.append(child)
        return ordered
```

- [ ] **Step 5: Run engine tests**

Run:

```bash
uv run pytest tests/unit/test_workflow_engine.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add fast_agent/core/runtime fast_agent/core/workflow/state.py fast_agent/core/workflow/engine.py tests/unit/test_workflow_engine.py
git commit -m "feat: add workflow engine"
```

## Task 8: SQLite Stores and Secret Store

**Files:**
- Create: `fast_agent/stores/__init__.py`
- Create: `fast_agent/stores/secrets.py`
- Create: `fast_agent/stores/workflows.py`
- Create: `fast_agent/stores/runs.py`
- Create: `fast_agent/stores/knowledge.py`
- Create: `tests/unit/test_sqlite_stores.py`

- [ ] **Step 1: Write failing store tests**

Create `tests/unit/test_sqlite_stores.py`:

```python
from pathlib import Path

from fast_agent.core.workflow.models import WorkflowDefinition
from fast_agent.stores.knowledge import SQLiteKnowledgeStore
from fast_agent.stores.runs import SQLiteRunStore
from fast_agent.stores.secrets import EnvSecretStore
from fast_agent.stores.workflows import SQLiteWorkflowStore


def sample_workflow():
    return WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "rag_qa",
            "name": "RAG QA",
            "inputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "outputs": {"schema": {"type": "object", "properties": {}, "required": []}},
            "nodes": [],
            "edges": [],
        }
    )


def test_sqlite_workflow_store_round_trip(tmp_path: Path):
    store = SQLiteWorkflowStore(tmp_path / "app.db")
    store.save_workflow(sample_workflow())

    loaded = store.get_workflow("rag_qa")

    assert loaded.id == "rag_qa"
    assert loaded.name == "RAG QA"


def test_sqlite_run_store_round_trip(tmp_path: Path):
    store = SQLiteRunStore(tmp_path / "app.db")
    run_id = store.create_run("rag_qa", {"question": "x"})
    store.complete_run(run_id, {"answer": "y"})

    run = store.get_run(run_id)

    assert run["workflow_id"] == "rag_qa"
    assert run["status"] == "succeeded"
    assert run["outputs"] == {"answer": "y"}


def test_sqlite_knowledge_store_records_document_and_chunks(tmp_path: Path):
    store = SQLiteKnowledgeStore(tmp_path / "app.db")
    store.create_knowledge_base("default", "Default KB")
    document_id = store.add_document("default", "product.md", "Product content")
    store.save_chunk_metadata(document_id, "chunk_1", "Product content", {"source": "product.md"})

    docs = store.list_documents("default")
    chunks = store.list_chunks(document_id)

    assert docs[0]["id"] == document_id
    assert chunks[0]["chunk_id"] == "chunk_1"


def test_env_secret_store_resolves_environment_variable(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "secret")
    store = EnvSecretStore()

    assert store.resolve("${OPENAI_API_KEY}") == "secret"
    assert store.resolve("plain") == "plain"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_sqlite_stores.py -v
```

Expected: FAIL because store modules do not exist.

- [ ] **Step 3: Implement SecretStore**

Create `fast_agent/stores/__init__.py`:

```python
```

Create `fast_agent/stores/secrets.py`:

```python
import os


class EnvSecretStore:
    def resolve(self, value: str) -> str:
        if value.startswith("${") and value.endswith("}"):
            name = value[2:-1]
            return os.environ[name]
        return value
```

- [ ] **Step 4: Implement SQLite workflow store**

Create `fast_agent/stores/workflows.py`:

```python
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fast_agent.core.workflow.models import WorkflowDefinition


class SQLiteWorkflowStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def save_workflow(self, workflow: WorkflowDefinition) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert or replace into workflows(id, name, definition_json) values (?, ?, ?)",
                (workflow.id, workflow.name, workflow.model_dump_json(by_alias=True)),
            )

    def get_workflow(self, workflow_id: str) -> WorkflowDefinition:
        with self._connect() as conn:
            row = conn.execute(
                "select definition_json from workflows where id = ?",
                (workflow_id,),
            ).fetchone()
        if row is None:
            raise KeyError(workflow_id)
        return WorkflowDefinition.model_validate(json.loads(row["definition_json"]))

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                "create table if not exists workflows (id text primary key, name text not null, definition_json text not null)"
            )

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
```

- [ ] **Step 5: Implement SQLite run store**

Create `fast_agent/stores/runs.py`:

```python
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from uuid import uuid4


class SQLiteRunStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def create_run(self, workflow_id: str, inputs: dict) -> str:
        run_id = f"run_{uuid4().hex}"
        with self._connect() as conn:
            conn.execute(
                "insert into runs(id, workflow_id, status, inputs_json, outputs_json) values (?, ?, ?, ?, ?)",
                (run_id, workflow_id, "running", json.dumps(inputs), json.dumps({})),
            )
        return run_id

    def complete_run(self, run_id: str, outputs: dict) -> None:
        with self._connect() as conn:
            conn.execute(
                "update runs set status = ?, outputs_json = ? where id = ?",
                ("succeeded", json.dumps(outputs), run_id),
            )

    def fail_run(self, run_id: str, error: dict) -> None:
        with self._connect() as conn:
            conn.execute(
                "update runs set status = ?, error_json = ? where id = ?",
                ("failed", json.dumps(error), run_id),
            )

    def get_run(self, run_id: str) -> dict:
        with self._connect() as conn:
            row = conn.execute("select * from runs where id = ?", (run_id,)).fetchone()
        if row is None:
            raise KeyError(run_id)
        return {
            "id": row["id"],
            "workflow_id": row["workflow_id"],
            "status": row["status"],
            "inputs": json.loads(row["inputs_json"]),
            "outputs": json.loads(row["outputs_json"]),
            "error": json.loads(row["error_json"]) if row["error_json"] else None,
        }

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                create table if not exists runs (
                  id text primary key,
                  workflow_id text not null,
                  status text not null,
                  inputs_json text not null,
                  outputs_json text not null,
                  error_json text
                )
                """
            )

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
```

- [ ] **Step 6: Implement SQLite knowledge store**

Create `fast_agent/stores/knowledge.py`:

```python
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from uuid import uuid4


class SQLiteKnowledgeStore:
    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self._init_db()

    def create_knowledge_base(self, kb_id: str, name: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert or replace into knowledge_bases(id, name) values (?, ?)",
                (kb_id, name),
            )

    def add_document(self, kb_id: str, source: str, content: str) -> str:
        document_id = f"doc_{uuid4().hex}"
        with self._connect() as conn:
            conn.execute(
                "insert into documents(id, kb_id, source, content) values (?, ?, ?, ?)",
                (document_id, kb_id, source, content),
            )
        return document_id

    def list_documents(self, kb_id: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("select * from documents where kb_id = ?", (kb_id,)).fetchall()
        return [dict(row) for row in rows]

    def save_chunk_metadata(
        self,
        document_id: str,
        chunk_id: str,
        content: str,
        metadata: dict,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                "insert or replace into chunks(chunk_id, document_id, content, metadata_json) values (?, ?, ?, ?)",
                (chunk_id, document_id, content, json.dumps(metadata)),
            )

    def list_chunks(self, document_id: str) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute("select * from chunks where document_id = ?", (document_id,)).fetchall()
        return [
            {
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "content": row["content"],
                "metadata": json.loads(row["metadata_json"]),
            }
            for row in rows
        ]

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("create table if not exists knowledge_bases (id text primary key, name text not null)")
            conn.execute(
                """
                create table if not exists documents (
                  id text primary key,
                  kb_id text not null,
                  source text not null,
                  content text not null
                )
                """
            )
            conn.execute(
                """
                create table if not exists chunks (
                  chunk_id text primary key,
                  document_id text not null,
                  content text not null,
                  metadata_json text not null
                )
                """
            )

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
```

- [ ] **Step 7: Run store tests**

Run:

```bash
uv run pytest tests/unit/test_sqlite_stores.py -v
```

Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add fast_agent/stores tests/unit/test_sqlite_stores.py
git commit -m "feat: add sqlite and secret stores"
```

## Task 9: Knowledge Loader, Splitter, and Embeddings

**Files:**
- Create: `fast_agent/knowledge/__init__.py`
- Create: `fast_agent/knowledge/loader.py`
- Create: `fast_agent/knowledge/splitter.py`
- Create: `fast_agent/knowledge/embeddings.py`
- Create: `tests/unit/test_knowledge_pipeline.py`

- [ ] **Step 1: Write failing knowledge tests**

Create `tests/unit/test_knowledge_pipeline.py`:

```python
from pathlib import Path

from fast_agent.knowledge.embeddings import HashEmbeddingProvider
from fast_agent.knowledge.loader import load_text_document
from fast_agent.knowledge.splitter import split_text


def test_load_text_document_reads_markdown(tmp_path: Path):
    path = tmp_path / "product.md"
    path.write_text("# Product\nSupports RAG workflows.", encoding="utf-8")

    document = load_text_document(path)

    assert document.source == str(path)
    assert "Supports RAG" in document.content


def test_split_text_creates_overlapping_chunks():
    chunks = split_text("abcdefghij", chunk_size=4, overlap=1)

    assert chunks == ["abcd", "defg", "ghij"]


def test_hash_embedding_provider_is_deterministic():
    provider = HashEmbeddingProvider(dimensions=8)

    assert provider.embed("hello") == provider.embed("hello")
    assert len(provider.embed("hello")) == 8
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_knowledge_pipeline.py -v
```

Expected: FAIL because knowledge modules do not exist.

- [ ] **Step 3: Implement loader**

Create `fast_agent/knowledge/__init__.py`:

```python
```

Create `fast_agent/knowledge/loader.py`:

```python
from pathlib import Path

from pydantic import BaseModel


class LoadedDocument(BaseModel):
    source: str
    content: str


def load_text_document(path: str | Path) -> LoadedDocument:
    file_path = Path(path)
    return LoadedDocument(source=str(file_path), content=file_path.read_text(encoding="utf-8"))
```

- [ ] **Step 4: Implement splitter**

Create `fast_agent/knowledge/splitter.py`:

```python
def split_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0:
        raise ValueError("overlap must be non-negative")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")
    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunk = text[start : start + chunk_size]
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(text):
            break
        start += chunk_size - overlap
    return chunks
```

- [ ] **Step 5: Implement deterministic embedding provider**

Create `fast_agent/knowledge/embeddings.py`:

```python
from __future__ import annotations

import hashlib


class HashEmbeddingProvider:
    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    def embed(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        values = []
        for index in range(self.dimensions):
            byte = digest[index % len(digest)]
            values.append((byte / 255.0) * 2.0 - 1.0)
        return values
```

- [ ] **Step 6: Run knowledge tests**

Run:

```bash
uv run pytest tests/unit/test_knowledge_pipeline.py -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add fast_agent/knowledge tests/unit/test_knowledge_pipeline.py
git commit -m "feat: add knowledge loading pipeline"
```

## Task 10: PromptTemplate Component

**Files:**
- Create: `fast_agent/components/__init__.py`
- Create: `fast_agent/components/prompt_template/__init__.py`
- Create: `fast_agent/components/prompt_template/schemas.py`
- Create: `fast_agent/components/prompt_template/jinja.py`
- Create: `tests/unit/test_prompt_template_component.py`

- [ ] **Step 1: Write failing prompt template tests**

Create `tests/unit/test_prompt_template_component.py`:

```python
from fast_agent.components.prompt_template.jinja import JinjaPromptTemplateComponent


def test_jinja_prompt_template_outputs_chat_messages():
    component = JinjaPromptTemplateComponent()

    result = component.execute(
        {"question": "What is X?", "documents": [{"content": "X is useful."}]},
        {
            "system_prompt": "You answer from context.",
            "template": "Context: {{ documents[0].content }}\nQuestion: {{ question }}",
            "output_format": "chat_messages",
        },
        None,
    )

    assert result.status == "succeeded"
    assert result.output["messages"][0]["role"] == "system"
    assert "X is useful" in result.output["messages"][1]["content"]
    assert result.output["variables_used"] == ["documents", "question"]
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_prompt_template_component.py -v
```

Expected: FAIL because prompt template component does not exist.

- [ ] **Step 3: Implement prompt template component**

Create `fast_agent/components/__init__.py`:

```python
```

Create `fast_agent/components/prompt_template/__init__.py`:

```python
from fast_agent.components.prompt_template.jinja import JinjaPromptTemplateComponent

__all__ = ["JinjaPromptTemplateComponent"]
```

Create `fast_agent/components/prompt_template/schemas.py`:

```python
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
```

Create `fast_agent/components/prompt_template/jinja.py`:

```python
from __future__ import annotations

import re

from jinja2 import Template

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
    return set(re.findall(r"{{\\s*([a-zA-Z_][a-zA-Z0-9_]*)", template))
```

- [ ] **Step 4: Run prompt template tests**

Run:

```bash
uv run pytest tests/unit/test_prompt_template_component.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/components tests/unit/test_prompt_template_component.py
git commit -m "feat: add prompt template component"
```

## Task 11: Chroma Vector Store and RAG Component

**Files:**
- Create: `fast_agent/stores/vectors.py`
- Create: `fast_agent/components/rag/__init__.py`
- Create: `fast_agent/components/rag/schemas.py`
- Create: `fast_agent/components/rag/chroma.py`
- Create: `tests/unit/test_rag_component.py`

- [ ] **Step 1: Write failing RAG tests**

Create `tests/unit/test_rag_component.py`:

```python
from pathlib import Path

from fast_agent.components.rag.chroma import ChromaRagComponent
from fast_agent.core.runtime.context import RunContext
from fast_agent.knowledge.embeddings import HashEmbeddingProvider
from fast_agent.stores.vectors import ChromaVectorStore


def test_chroma_rag_component_returns_documents_and_citations(tmp_path: Path):
    vector_store = ChromaVectorStore(path=tmp_path / "chroma", collection="default")
    embeddings = HashEmbeddingProvider(dimensions=16)
    vector_store.upsert_chunks(
        kb_id="default",
        chunks=[
            {
                "chunk_id": "chunk_1",
                "content": "Fast Agent supports JSON workflows.",
                "metadata": {"source": "product.md"},
                "embedding": embeddings.embed("Fast Agent supports JSON workflows."),
            }
        ],
    )
    component = ChromaRagComponent()
    context = RunContext(
        run_id="run_1",
        workflow_id="rag_qa",
        stores={"vectors": vector_store, "embeddings": embeddings},
    )

    result = component.execute(
        {"query": "What workflows are supported?", "knowledge_base_ids": ["default"], "top_k": 1},
        {},
        context,
    )

    assert result.status == "succeeded"
    assert result.output["documents"][0]["id"] == "chunk_1"
    assert result.output["citations"][0]["document_id"] == "chunk_1"
    assert result.usage["retrieval_count"] == 1
```

- [ ] **Step 2: Run RAG tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_rag_component.py -v
```

Expected: FAIL because Chroma vector store and RAG component do not exist.

- [ ] **Step 3: Implement Chroma vector store**

Create `fast_agent/stores/vectors.py`:

```python
from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb


class ChromaVectorStore:
    def __init__(self, path: str | Path, collection: str) -> None:
        self.client = chromadb.PersistentClient(path=str(path))
        self.collection = self.client.get_or_create_collection(collection)

    def upsert_chunks(self, kb_id: str, chunks: list[dict[str, Any]]) -> None:
        self.collection.upsert(
            ids=[chunk["chunk_id"] for chunk in chunks],
            documents=[chunk["content"] for chunk in chunks],
            embeddings=[chunk["embedding"] for chunk in chunks],
            metadatas=[
                {
                    **chunk.get("metadata", {}),
                    "kb_id": kb_id,
                    "chunk_id": chunk["chunk_id"],
                }
                for chunk in chunks
            ],
        )

    def search(
        self,
        query_embedding: list[float],
        top_k: int,
        filters: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        where = filters or None
        result = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where=where,
        )
        documents = result.get("documents", [[]])[0]
        ids = result.get("ids", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]
        rows = []
        for index, chunk_id in enumerate(ids):
            distance = distances[index] if index < len(distances) else None
            rows.append(
                {
                    "id": chunk_id,
                    "content": documents[index],
                    "score": 1.0 - distance if isinstance(distance, (int, float)) else None,
                    "metadata": metadatas[index] or {},
                    "source": (metadatas[index] or {}).get("source"),
                }
            )
        return rows
```

- [ ] **Step 4: Implement RAG schemas and component**

Create `fast_agent/components/rag/__init__.py`:

```python
from fast_agent.components.rag.chroma import ChromaRagComponent

__all__ = ["ChromaRagComponent"]
```

Create `fast_agent/components/rag/schemas.py`:

```python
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
```

Create `fast_agent/components/rag/chroma.py`:

```python
from __future__ import annotations

from fast_agent.components.rag.schemas import RAG_CONFIG_SCHEMA, RAG_INPUT_SCHEMA, RAG_OUTPUT_SCHEMA
from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult


class ChromaRagComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="rag",
        provider="chroma",
        version="0.1.0",
        display_name="Chroma RAG",
        description="Retrieve documents from Chroma",
        input_schema=RAG_INPUT_SCHEMA,
        output_schema=RAG_OUTPUT_SCHEMA,
        config_schema=RAG_CONFIG_SCHEMA,
    )

    def execute(self, input, config, context):
        query = input["query"]
        top_k = input.get("top_k") or config.get("default_top_k") or 5
        filters = input.get("filters")
        embeddings = context.stores["embeddings"]
        vector_store = context.stores["vectors"]
        documents = vector_store.search(
            query_embedding=embeddings.embed(query),
            top_k=top_k,
            filters=filters,
        )
        citations = [
            {
                "document_id": document["id"],
                "source": document.get("source"),
                "span": {"start": None, "end": None},
                "quote": document.get("content"),
                "metadata": document.get("metadata", {}),
            }
            for document in documents
        ]
        return ComponentResult.succeeded(
            output={"query": query, "documents": documents, "citations": citations},
            usage={"retrieval_count": len(documents), "rerank_count": 0},
        )
```

- [ ] **Step 5: Run RAG tests**

Run:

```bash
uv run pytest tests/unit/test_rag_component.py -v
```

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add fast_agent/stores/vectors.py fast_agent/components/rag tests/unit/test_rag_component.py
git commit -m "feat: add chroma rag component"
```

## Task 12: OpenAI-Compatible LLM Component

**Files:**
- Create: `fast_agent/components/llm/__init__.py`
- Create: `fast_agent/components/llm/schemas.py`
- Create: `fast_agent/components/llm/openai_compatible.py`
- Create: `tests/unit/test_llm_component.py`

- [ ] **Step 1: Write failing LLM tests**

Create `tests/unit/test_llm_component.py`:

```python
import httpx

from fast_agent.components.llm.openai_compatible import OpenAICompatibleLLMComponent
from fast_agent.core.runtime.context import RunContext
from fast_agent.stores.secrets import EnvSecretStore


def test_openai_compatible_llm_posts_chat_completion(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "secret")
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers["authorization"]
        captured["json"] = request.read().decode()
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"role": "assistant", "content": "Answer"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3},
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    component = OpenAICompatibleLLMComponent(http_client=client)
    context = RunContext(
        run_id="run_1",
        workflow_id="rag_qa",
        secrets=EnvSecretStore(),
    )

    result = component.execute(
        {"messages": [{"role": "user", "content": "Hello"}]},
        {
            "model": "test-model",
            "base_url": "https://example.test/v1",
            "api_key": "${OPENAI_API_KEY}",
            "default_temperature": 0.2,
            "default_max_tokens": 100,
        },
        context,
    )

    assert result.status == "succeeded"
    assert result.output["message"]["content"] == "Answer"
    assert result.usage["total_tokens"] == 3
    assert captured["authorization"] == "Bearer secret"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
uv run pytest tests/unit/test_llm_component.py -v
```

Expected: FAIL because LLM component does not exist.

- [ ] **Step 3: Implement LLM schemas and component**

Create `fast_agent/components/llm/__init__.py`:

```python
from fast_agent.components.llm.openai_compatible import OpenAICompatibleLLMComponent

__all__ = ["OpenAICompatibleLLMComponent"]
```

Create `fast_agent/components/llm/schemas.py`:

```python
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
```

Create `fast_agent/components/llm/openai_compatible.py`:

```python
from __future__ import annotations

import httpx

from fast_agent.components.llm.schemas import LLM_CONFIG_SCHEMA, LLM_INPUT_SCHEMA, LLM_OUTPUT_SCHEMA
from fast_agent.core.components.base import (
    BaseComponent,
    ComponentError,
    ComponentMetadata,
    ComponentResult,
    ErrorType,
)


class OpenAICompatibleLLMComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="llm",
        provider="openai_compatible",
        version="0.1.0",
        display_name="OpenAI Compatible LLM",
        description="Call an OpenAI-compatible chat completions API",
        input_schema=LLM_INPUT_SCHEMA,
        output_schema=LLM_OUTPUT_SCHEMA,
        config_schema=LLM_CONFIG_SCHEMA,
        capabilities={"streaming": False, "tool_calling": True, "json_mode": True},
    )

    def __init__(self, http_client: httpx.Client | None = None) -> None:
        self.http_client = http_client or httpx.Client()

    def execute(self, input, config, context):
        api_key = context.secrets.resolve(config["api_key"]) if context and context.secrets else config["api_key"]
        payload = {
            "model": input.get("model") or config["model"],
            "messages": input["messages"],
            "temperature": input.get("temperature", config.get("default_temperature", 0.2)),
            "max_tokens": input.get("max_tokens", config.get("default_max_tokens", 1000)),
            "stream": False,
        }
        if input.get("tools"):
            payload["tools"] = input["tools"]
            payload["tool_choice"] = input.get("tool_choice", "auto")
        if input.get("response_format"):
            payload["response_format"] = input["response_format"]

        try:
            response = self.http_client.post(
                f"{config['base_url'].rstrip('/')}/chat/completions",
                headers={"authorization": f"Bearer {api_key}"},
                json=payload,
                timeout=config.get("timeout_seconds", 60),
            )
            response.raise_for_status()
            data = response.json()
        except httpx.TimeoutException as exc:
            return ComponentResult.failed(
                ComponentError(
                    code="LLM_TIMEOUT",
                    message=str(exc),
                    type=ErrorType.TIMEOUT,
                    retryable=True,
                    provider="openai_compatible",
                )
            )
        except httpx.HTTPError as exc:
            return ComponentResult.failed(
                ComponentError(
                    code="LLM_PROVIDER_ERROR",
                    message=str(exc),
                    type=ErrorType.PROVIDER_ERROR,
                    retryable=False,
                    provider="openai_compatible",
                )
            )

        choice = data["choices"][0]
        message = choice["message"]
        return ComponentResult.succeeded(
            output={
                "message": message,
                "tool_calls": message.get("tool_calls", []),
                "finish_reason": choice.get("finish_reason"),
                "raw": data,
            },
            usage=data.get("usage", {}),
            metadata={"provider": "openai_compatible", "model": payload["model"]},
        )
```

- [ ] **Step 4: Run LLM tests**

Run:

```bash
uv run pytest tests/unit/test_llm_component.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/components/llm tests/unit/test_llm_component.py
git commit -m "feat: add openai compatible llm component"
```

## Task 13: Input and Output Components plus Registry Factory

**Files:**
- Create: `fast_agent/components/input/__init__.py`
- Create: `fast_agent/components/input/component.py`
- Create: `fast_agent/components/output/__init__.py`
- Create: `fast_agent/components/output/component.py`
- Create: `fast_agent/components/registry.py`
- Modify: `fast_agent/core/workflow/engine.py`
- Create: `tests/contract/test_rag_qa_workflow.py`

- [ ] **Step 1: Write failing contract workflow test**

Create `tests/contract/test_rag_qa_workflow.py`:

```python
from pathlib import Path

from fast_agent.components.registry import build_default_registry
from fast_agent.core.components.base import BaseComponent, ComponentMetadata, ComponentResult
from fast_agent.core.workflow.engine import WorkflowEngine
from fast_agent.core.workflow.models import WorkflowDefinition


class FakeLLMComponent(BaseComponent):
    metadata = ComponentMetadata(
        type="llm",
        provider="fake",
        version="0.1.0",
        display_name="Fake LLM",
        description="Return a deterministic answer",
        input_schema={"type": "object"},
        output_schema={"type": "object"},
        config_schema={"type": "object"},
    )

    def execute(self, input, config, context):
        return ComponentResult.succeeded(
            output={
                "message": {"role": "assistant", "content": "Fast Agent supports JSON workflows."},
                "tool_calls": [],
                "finish_reason": "stop",
                "raw": {},
            },
            usage={"total_tokens": 5},
        )


def test_rag_qa_workflow_executes_with_fake_llm(tmp_path: Path):
    registry = build_default_registry()
    registry.register(FakeLLMComponent)
    workflow = WorkflowDefinition.model_validate(
        {
            "schema_version": "0.1.0",
            "id": "rag_qa",
            "name": "RAG QA",
            "inputs": {
                "schema": {
                    "type": "object",
                    "properties": {"question": {"type": "string"}},
                    "required": ["question"],
                }
            },
            "outputs": {
                "schema": {
                    "type": "object",
                    "properties": {
                        "answer": {"type": "string"},
                        "usage": {"type": "object"},
                    },
                    "required": ["answer"],
                }
            },
            "nodes": [
                {"id": "build_prompt", "type": "prompt_template", "provider": "jinja", "version": "0.1.0", "config": {"template": "Question: {{ question }}"}},
                {"id": "answer_llm", "type": "llm", "provider": "fake", "version": "0.1.0", "config": {}},
            ],
            "edges": [
                {"from": "input", "to": "build_prompt", "mapping": {"question": "$.inputs.question"}},
                {"from": "build_prompt", "to": "answer_llm", "mapping": {"messages": "$.nodes.build_prompt.outputs.messages"}},
                {"from": "answer_llm", "to": "output", "mapping": {"answer": "$.nodes.answer_llm.outputs.message.content", "usage": "$.nodes.answer_llm.usage"}},
            ],
        }
    )

    result = WorkflowEngine(registry).run(workflow, {"question": "What is supported?"})

    assert result.outputs["answer"] == "Fast Agent supports JSON workflows."
    assert result.outputs["usage"] == {"total_tokens": 5}
```

- [ ] **Step 2: Run contract test to verify it fails**

Run:

```bash
uv run pytest tests/contract/test_rag_qa_workflow.py -v
```

Expected: FAIL because `build_default_registry` and system components do not exist or usage mapping is not exposed.

- [ ] **Step 3: Implement input and output components**

Create `fast_agent/components/input/__init__.py`:

```python
from fast_agent.components.input.component import InputComponent

__all__ = ["InputComponent"]
```

Create `fast_agent/components/input/component.py`:

```python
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
```

Create `fast_agent/components/output/__init__.py`:

```python
from fast_agent.components.output.component import OutputComponent

__all__ = ["OutputComponent"]
```

Create `fast_agent/components/output/component.py`:

```python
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
```

- [ ] **Step 4: Implement default registry factory**

Create `fast_agent/components/registry.py`:

```python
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
```

- [ ] **Step 5: Expose node usage in mapping state**

Modify `fast_agent/core/workflow/state.py` inside `RunState.as_mapping_state` so each node includes `usage`:

```python
"usage": node.usage,
```

This should already exist from Task 7. If it does not, add it.

- [ ] **Step 6: Run contract test**

Run:

```bash
uv run pytest tests/contract/test_rag_qa_workflow.py -v
```

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add fast_agent/components/input fast_agent/components/output fast_agent/components/registry.py fast_agent/core/workflow/state.py tests/contract/test_rag_qa_workflow.py
git commit -m "feat: add default components registry"
```

## Task 14: Example Workflow and Knowledge File

**Files:**
- Create: `examples/rag_qa.workflow.json`
- Create: `examples/knowledge/product.md`
- Modify: `README.md`

- [ ] **Step 1: Write example workflow file**

Create `examples/rag_qa.workflow.json`:

```json
{
  "schema_version": "0.1.0",
  "id": "rag_qa",
  "name": "RAG QA",
  "description": "A minimal local RAG QA workflow",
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
  "nodes": [
    {
      "id": "retrieve_docs",
      "type": "rag",
      "provider": "chroma",
      "version": "0.1.0",
      "config": {
        "default_knowledge_base_ids": ["default"],
        "default_top_k": 5
      }
    },
    {
      "id": "build_prompt",
      "type": "prompt_template",
      "provider": "jinja",
      "version": "0.1.0",
      "config": {
        "system_prompt": "You are a rigorous knowledge-base QA assistant.",
        "template": "Answer using the context below.\n\nContext:\n{{ documents }}\n\nQuestion: {{ question }}"
      }
    },
    {
      "id": "answer_llm",
      "type": "llm",
      "provider": "openai_compatible",
      "version": "0.1.0",
      "config": {
        "model": "gpt-4.1-mini",
        "base_url": "${OPENAI_BASE_URL}",
        "api_key": "${OPENAI_API_KEY}",
        "default_temperature": 0.2,
        "default_max_tokens": 1000
      }
    }
  ],
  "edges": [
    {
      "from": "input",
      "to": "retrieve_docs",
      "mapping": {
        "query": "$.inputs.question"
      }
    },
    {
      "from": "input",
      "to": "build_prompt",
      "mapping": {
        "question": "$.inputs.question"
      }
    },
    {
      "from": "retrieve_docs",
      "to": "build_prompt",
      "mapping": {
        "documents": "$.nodes.retrieve_docs.outputs.documents"
      }
    },
    {
      "from": "build_prompt",
      "to": "answer_llm",
      "mapping": {
        "messages": "$.nodes.build_prompt.outputs.messages"
      }
    },
    {
      "from": "answer_llm",
      "to": "output",
      "mapping": {
        "answer": "$.nodes.answer_llm.outputs.message.content",
        "usage": "$.nodes.answer_llm.usage"
      }
    },
    {
      "from": "retrieve_docs",
      "to": "output",
      "mapping": {
        "citations": "$.nodes.retrieve_docs.outputs.citations"
      }
    }
  ],
  "metadata": {
    "tags": ["rag", "v0"],
    "ui": {}
  }
}
```

- [ ] **Step 2: Write example knowledge file**

Create `examples/knowledge/product.md`:

```markdown
# Fast Agent Product Notes

Fast Agent is a lightweight JSON-driven Agent Workflow Engine.

The V0 workflow supports local RAG question answering with SQLite metadata storage and Chroma vector retrieval.
```

- [ ] **Step 3: Update README with the V0 scope**

Replace `README.md`:

````markdown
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
````
```

- [ ] **Step 4: Validate example JSON parses**

Run:

```bash
uv run python -c "import json; json.load(open('examples/rag_qa.workflow.json', encoding='utf-8')); print('ok')"
```

Expected: prints `ok`.

- [ ] **Step 5: Commit**

```bash
git add README.md examples/rag_qa.workflow.json examples/knowledge/product.md
git commit -m "docs: add rag qa example workflow"
```

## Task 15: FastAPI Thin Wrapper

**Files:**
- Create: `fast_agent/api/__init__.py`
- Create: `fast_agent/api/main.py`
- Create: `fast_agent/api/routes/__init__.py`
- Create: `fast_agent/api/routes/workflows.py`
- Create: `fast_agent/api/routes/runs.py`
- Create: `fast_agent/api/routes/knowledge.py`
- Create: `tests/contract/test_api_workflow_run.py`

- [ ] **Step 1: Write failing API contract test**

Create `tests/contract/test_api_workflow_run.py`:

```python
from fastapi.testclient import TestClient

from fast_agent.api.main import create_app


def test_health_endpoint():
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run API test to verify it fails**

Run:

```bash
uv run pytest tests/contract/test_api_workflow_run.py -v
```

Expected: FAIL because `fast_agent.api.main` does not exist.

- [ ] **Step 3: Implement API app and route modules**

Create `fast_agent/api/__init__.py`:

```python
```

Create `fast_agent/api/routes/__init__.py`:

```python
```

Create `fast_agent/api/main.py`:

```python
from fastapi import FastAPI

from fast_agent.api.routes import knowledge, runs, workflows


def create_app() -> FastAPI:
    app = FastAPI(title="Fast Agent", version="0.1.0")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(workflows.router)
    app.include_router(runs.router)
    app.include_router(knowledge.router)
    return app


app = create_app()
```

Create `fast_agent/api/routes/workflows.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.get("")
def list_workflows():
    return {"items": []}
```

Create `fast_agent/api/routes/runs.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/runs", tags=["runs"])


@router.get("/{run_id}")
def get_run(run_id: str):
    return {"id": run_id}
```

Create `fast_agent/api/routes/knowledge.py`:

```python
from fastapi import APIRouter

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge"])


@router.get("/{kb_id}")
def get_knowledge_base(kb_id: str):
    return {"id": kb_id}
```

- [ ] **Step 4: Run API test**

Run:

```bash
uv run pytest tests/contract/test_api_workflow_run.py -v
```

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add fast_agent/api tests/contract/test_api_workflow_run.py
git commit -m "feat: add fastapi app shell"
```

## Task 16: Final Verification

**Files:**
- Modify only files needed to fix test failures discovered by this task.

- [ ] **Step 1: Run the full test suite**

Run:

```bash
uv run pytest -v
```

Expected: PASS for all unit and contract tests.

- [ ] **Step 2: Run import smoke check**

Run:

```bash
uv run python -c "from fast_agent.components.registry import build_default_registry; print(len(build_default_registry().metadata()))"
```

Expected: prints `5`.

- [ ] **Step 3: Run API smoke check**

Run:

```bash
uv run python -c "from fast_agent.api.main import create_app; app=create_app(); print(app.title)"
```

Expected: prints `Fast Agent`.

- [ ] **Step 4: Check git status**

Run:

```bash
git status --short
```

Expected: no output.

- [ ] **Step 5: Commit any verification fixes**

If Step 1, Step 2, or Step 3 required fixes, commit the exact files changed:

```bash
git add <changed-files>
git commit -m "fix: stabilize v0 workflow implementation"
```

If no files changed, do not create an empty commit.

## Self-Review

Spec coverage:

```text
Workflow JSON schema: Tasks 4, 5, 6, 14.
ComponentRegistry and component protocol: Tasks 2, 3, 13.
ComponentResult and ComponentError: Task 2.
Workflow Engine: Tasks 5, 6, 7.
SQLite stores: Task 8.
Chroma vector store: Task 11.
Knowledge loading, splitting, embeddings: Task 9.
PromptTemplate: Task 10.
RAG component: Task 11.
LLM component: Task 12.
FastAPI thin wrapper: Task 15.
Example RAG workflow: Task 14.
Final verification: Task 16.
```

Placeholder scan result: no incomplete marker text is present.

Type consistency:

```text
ComponentResult.succeeded and ComponentResult.failed are introduced in Task 2 and used consistently afterward.
ComponentRegistry.register and resolve are introduced in Task 3 and used consistently afterward.
WorkflowDefinition, Node, and Edge are introduced in Task 4 and reused by stores, engine, and tests.
RunContext is introduced in Task 7 and reused by RAG and LLM components.
```
