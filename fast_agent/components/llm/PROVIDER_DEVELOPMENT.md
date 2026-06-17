# LLM Provider 开发规范

本文档说明如何给 `llm` 组件新增 provider。

当前 V0 provider：

```text
llm/openai_compatible
```

## 1. 必须遵守的 LLM 协议

新增 LLM provider 必须使用：

```text
LLM_INPUT_SCHEMA
LLM_OUTPUT_SCHEMA
LLM_CONFIG_SCHEMA
```

这些 schema 定义在：

```text
fast_agent/components/llm/schemas.py
```

## 2. 输入协议

核心输入：

- `messages`：必填，聊天消息数组。
- `model`：可选，运行时覆盖 config 中的模型。
- `temperature`：可选。
- `max_tokens`：可选。
- `stream`：协议预留字段，V0 默认非流式。
- `tools`：工具调用定义。
- `tool_choice`：工具选择策略。
- `response_format`：JSON mode 或结构化输出相关配置。
- `provider_options`：provider-specific 透传字段。

## 3. 输出协议

核心输出：

- `message`：模型返回的 assistant message。
- `tool_calls`：工具调用列表，没有则返回空列表。
- `finish_reason`：结束原因。
- `raw`：原始 provider 响应，便于调试。

token 用量放在：

```python
ComponentResult.usage
```

不要放进 `output`。

## 4. 配置协议

核心配置：

- `model`
- `base_url`
- `api_key`
- `default_temperature`
- `default_max_tokens`
- `timeout_seconds`
- `provider_options`

密钥字段可以是明文，也可以是环境变量占位：

```text
${OPENAI_API_KEY}
```

如果 context 中有 `secrets`，provider 应调用：

```python
context.secrets.resolve(config["api_key"])
```

## 5. 错误处理

LLM provider 是外部边界，必须重点处理：

- missing secret -> `AUTH_ERROR`
- timeout -> `TIMEOUT`
- HTTP/API 错误 -> `PROVIDER_ERROR`
- 畸形 200 响应 -> `PROVIDER_ERROR`

不要让 KeyError、IndexError、HTTPError 等异常直接穿透。

## 6. provider_options 合并

推荐规则：

```python
payload.update(config.get("provider_options", {}))
payload.update(input.get("provider_options", {}))
```

这样运行时输入可以覆盖节点默认配置。

## 7. 测试建议

新增 LLM provider 至少测试：

- 请求 URL、headers、payload 构造。
- API key 解析。
- 成功响应解析。
- usage 输出。
- missing secret。
- timeout 或 provider error。
- 畸形响应。

HTTP provider 应使用 `httpx.MockTransport`。
