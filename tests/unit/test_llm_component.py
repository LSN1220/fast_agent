import json

import httpx

from fast_agent.components.llm.openai_compatible import OpenAICompatibleLLMComponent
from fast_agent.core.components.base import ErrorType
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
        {"messages": [{"role": "user", "content": "Hello"}], "provider_options": {"seed": 7}},
        {
            "model": "test-model",
            "base_url": "https://example.test/v1",
            "api_key": "${OPENAI_API_KEY}",
            "default_temperature": 0.2,
            "default_max_tokens": 100,
            "provider_options": {"parallel_tool_calls": False, "seed": 3},
        },
        context,
    )

    assert result.status == "succeeded"
    assert result.output["message"]["content"] == "Answer"
    assert result.usage["total_tokens"] == 3
    assert captured["url"] == "https://example.test/v1/chat/completions"
    assert captured["authorization"] == "Bearer secret"
    assert json.loads(captured["json"]) == {
        "model": "test-model",
        "messages": [{"role": "user", "content": "Hello"}],
        "temperature": 0.2,
        "max_tokens": 100,
        "stream": False,
        "parallel_tool_calls": False,
        "seed": 7,
    }


def test_openai_compatible_llm_returns_auth_error_for_missing_secret():
    component = OpenAICompatibleLLMComponent()
    context = RunContext(run_id="run_1", workflow_id="rag_qa", secrets=EnvSecretStore())

    result = component.execute(
        {"messages": [{"role": "user", "content": "Hello"}]},
        {
            "model": "test-model",
            "base_url": "https://example.test/v1",
            "api_key": "${MISSING_OPENAI_API_KEY}",
        },
        context,
    )

    assert result.status == "failed"
    assert result.error.code == "LLM_AUTH_ERROR"
    assert result.error.type == ErrorType.AUTH_ERROR
    assert result.error.retryable is False


def test_openai_compatible_llm_returns_provider_error_for_malformed_response(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "secret")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": []})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    component = OpenAICompatibleLLMComponent(http_client=client)
    context = RunContext(run_id="run_1", workflow_id="rag_qa", secrets=EnvSecretStore())

    result = component.execute(
        {"messages": [{"role": "user", "content": "Hello"}]},
        {
            "model": "test-model",
            "base_url": "https://example.test/v1",
            "api_key": "${OPENAI_API_KEY}",
        },
        context,
    )

    assert result.status == "failed"
    assert result.error.code == "LLM_PROVIDER_ERROR"
    assert result.error.type == ErrorType.PROVIDER_ERROR
    assert result.error.retryable is False
