# 新增 Provider 通用规范

本文档说明如何给已有组件类型新增 provider。

Provider 是“同一种组件协议下的不同实现方式”。例如：

```text
llm/openai_compatible
llm/anthropic
rag/chroma
rag/milvus
prompt_template/jinja
prompt_template/mustache
```

## 1. Provider 不能改变组件类型协议

新增 provider 的第一原则：

```text
服从已有 component type 的 input/output/config 协议。
```

例如 `llm` provider 必须接受 `LLM_INPUT_SCHEMA`，输出 `LLM_OUTPUT_SCHEMA`。

如果某个 provider 有额外能力，不要修改通用协议字段来迁就它，应放入：

```text
provider_options
capabilities
capabilities_schema
```

## 2. Provider 的定位

Provider 负责适配外部实现细节，例如：

- HTTP API 调用方式。
- SDK 调用方式。
- 外部系统返回格式转换。
- 错误码和异常转换。
- provider-specific options 透传。

Provider 不应该负责：

- 改 workflow JSON 结构。
- 改 WorkflowEngine 执行逻辑。
- 改其他组件类型的协议。
- 在内部硬编码业务 workflow。

## 3. 文件命名

新增 provider 建议放在对应组件类型目录下：

```text
fast_agent/components/<component_type>/<provider>.py
```

例如：

```text
fast_agent/components/llm/anthropic.py
fast_agent/components/rag/milvus.py
fast_agent/components/prompt_template/mustache.py
```

并在对应 `__init__.py` 中导出。

## 4. metadata 要求

Provider 必须提供独立 metadata：

```python
metadata = ComponentMetadata(
    type="<component_type>",
    provider="<provider_name>",
    version="0.1.0",
    ...
)
```

`type` 必须与组件类型一致。`provider` 用来区分实现方式。

## 5. 错误处理要求

Provider 面对外部系统时，要把可预期错误转换为 `ComponentResult.failed`。

常见映射：

- 鉴权失败：`ErrorType.AUTH_ERROR`
- 超时：`ErrorType.TIMEOUT`
- 限流：`ErrorType.RATE_LIMIT`
- 外部 provider 返回错误或畸形响应：`ErrorType.PROVIDER_ERROR`
- 本地参数或配置错误：`ErrorType.VALIDATION_ERROR`

不要让外部 API 的原始异常直接泄漏到 WorkflowEngine。

## 6. provider_options 规则

`provider_options` 是扩展字段。

建议合并规则：

```text
config.provider_options 作为默认值
input.provider_options 覆盖 config.provider_options
```

这样 workflow 可以提供默认配置，运行时输入也可以做局部覆盖。

## 7. 测试要求

新增 provider 至少要测试：

- 成功路径。
- provider_options 是否按预期透传或生效。
- 鉴权/配置错误。
- 外部 provider 错误或畸形响应。
- usage 和 metadata 是否稳定输出。

外部 HTTP provider 应优先使用 `httpx.MockTransport`，不要在测试中调用真实网络。

## 8. 注册要求

如果 provider 属于默认能力，加入：

```text
fast_agent/components/registry.py
```

如果不是默认能力，只需要保证可以被手动注册：

```python
registry.register(MyProviderComponent)
```

## 9. 给 Codex 的开发提示模板

```text
请先阅读 fast_agent/components/PROVIDER_DEVELOPMENT.md
和 fast_agent/components/<component_type>/PROVIDER_DEVELOPMENT.md。
我要给 <component_type> 新增 provider <provider_name>。
请保持现有 schema 不变，只新增 provider 实现和测试。
如果确实需要改通用协议，请先说明兼容性影响，不要直接修改。
```
