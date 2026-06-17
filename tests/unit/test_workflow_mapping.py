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
