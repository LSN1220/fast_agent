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
