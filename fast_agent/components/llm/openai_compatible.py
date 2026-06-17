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
        try:
            # api_key 可以写成 ${ENV_NAME}，由 EnvSecretStore 在运行时解析，避免密钥进入 workflow JSON 明文。
            api_key = context.secrets.resolve(config["api_key"]) if context and context.secrets else config["api_key"]
        except KeyError as exc:
            return ComponentResult.failed(
                ComponentError(
                    code="LLM_AUTH_ERROR",
                    message=str(exc),
                    type=ErrorType.AUTH_ERROR,
                    retryable=False,
                    provider="openai_compatible",
                )
            )

        payload = {
            "model": input.get("model") or config["model"],
            "messages": input["messages"],
            "temperature": input.get("temperature", config.get("default_temperature", 0.2)),
            "max_tokens": input.get("max_tokens", config.get("default_max_tokens", 1000)),
            "stream": False,
        }
        # provider_options 是扩展口：config 提供默认值，input 在单次调用中覆盖默认值。
        payload.update(config.get("provider_options", {}))
        payload.update(input.get("provider_options", {}))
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

        try:
            choice = data["choices"][0]
            message = choice["message"]
        except (KeyError, IndexError, TypeError) as exc:
            # 外部 provider 即使返回 200，也可能结构畸形；统一转成 provider error，保持组件协议稳定。
            return ComponentResult.failed(
                ComponentError(
                    code="LLM_PROVIDER_ERROR",
                    message=f"Malformed provider response: {exc}",
                    type=ErrorType.PROVIDER_ERROR,
                    retryable=False,
                    provider="openai_compatible",
                )
            )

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
