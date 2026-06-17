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
