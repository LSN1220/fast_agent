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
    # 组件失败时统一返回这个错误信封，避免 provider 的原始异常直接泄漏给 WorkflowEngine。
    code: str
    message: str
    type: ErrorType
    retryable: bool = False
    details: dict[str, Any] = Field(default_factory=dict)
    provider: str | None = None


class ComponentResult(BaseModel):
    # 所有组件只通过 ComponentResult 交付结果；output 放业务输出，usage 放 token/检索等计量信息。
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
    # (type, provider, version) 是组件注册和 workflow JSON 复刻的稳定身份。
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
        # input 来自边映射，config 来自节点静态配置，context 由运行时注入 stores/secrets 等依赖。
        raise NotImplementedError
