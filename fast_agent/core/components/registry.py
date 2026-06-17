from __future__ import annotations

from fast_agent.core.components.base import BaseComponent, ComponentMetadata


class ComponentNotFoundError(LookupError):
    pass


class ComponentRegistry:
    def __init__(self) -> None:
        # 用三元组而不是类名注册，方便同一种组件类型挂多个 provider 和版本。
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
