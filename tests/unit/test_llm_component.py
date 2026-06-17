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
