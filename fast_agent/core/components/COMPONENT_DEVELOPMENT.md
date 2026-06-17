# 新增组件类型开发规范

本文档放在组件核心协议旁边，用来指导后续新增一种“组件类型”。

如果你要新增的是同一组件类型下的另一种实现方式，例如给 `llm` 新增 `anthropic`，不要从这里开始，应该先读：

```text
fast_agent/components/PROVIDER_DEVELOPMENT.md
fast_agent/components/<component_type>/PROVIDER_DEVELOPMENT.md
```

## 1. 什么情况需要新增组件类型

只有当新能力无法自然归入已有组件类型时，才新增组件类型。

已有 V0 组件类型：

```text
input
output
prompt_template
rag
llm
```

适合新增组件类型的例子：

- `agent`：有独立推理循环、工具调用、计划执行状态。
- `tool`：对外部系统做动作，例如搜索、写文件、调用业务 API。
- `memory`：读写长期记忆或会话记忆。
- `router`：根据输入选择后续路径或模型。

不适合新增组件类型的例子：

- 给 `llm` 接入一个新模型厂商。这应该是新增 `llm` provider。
- 给 `rag` 接入一个新向量库。这应该是新增 `rag` provider。
- 给 prompt 换一种模板引擎。这应该是新增 `prompt_template` provider。

## 2. 组件协议必须保持稳定

所有组件都必须继承：

```python
BaseComponent
```

并提供：

```python
metadata: ComponentMetadata
execute(input, config, context) -> ComponentResult
```

### metadata

`metadata` 是平台识别组件的契约。

必须包含：

- `type`：组件类型，例如 `llm`、`rag`、`agent`。
- `provider`：实现方式，例如 `openai_compatible`、`chroma`、`react`。
- `version`：组件协议版本，例如 `0.1.0`。
- `display_name`：给 UI 或文档展示的人类可读名称。
- `description`：一句话说明组件做什么。
- `input_schema`：输入协议。
- `output_schema`：输出协议。
- `config_schema`：节点配置协议。

可选包含：

- `capabilities_schema`：能力声明 schema。
- `capabilities`：当前 provider 支持的能力。
- `error_codes`：组件可能返回的错误码。
- `examples`：示例输入输出。

## 3. input / config / context 的边界

组件执行入口：

```python
execute(input, config, context)
```

三者的职责不要混用：

- `input`：来自 workflow 边映射的运行时数据。
- `config`：来自 workflow JSON 节点配置，属于静态配置。
- `context`：由运行时注入，包含 `run_id`、`workflow_id`、`node_id`、`stores`、`secrets`、`metadata`。

例子：

```text
用户问题 -> input
模型名称 -> config
向量库 / 密钥仓库 -> context
```

## 4. ComponentResult 是唯一返回出口

组件不要直接返回普通 dict，也不要让可预期的业务错误抛出到 WorkflowEngine。

成功：

```python
return ComponentResult.succeeded(
    output={...},
    usage={...},
    metadata={...},
)
```

失败：

```python
return ComponentResult.failed(
    ComponentError(
        code="SOME_ERROR",
        message="可读错误信息",
        type=ErrorType.PROVIDER_ERROR,
        retryable=False,
        provider="provider_name",
    )
)
```

WorkflowEngine 会兜底捕获异常，但那是最后防线。组件自身应尽量把可预期错误转换为 `ComponentResult.failed`。

## 5. Schema 设计要求

新增组件类型时，先定义 schema，再写实现。

schema 应该满足：

- 字段名稳定、可读、能长期演进。
- 必填字段尽量少，V0 保持轻量。
- 为后续扩展预留 `provider_options`。
- 输出字段要能被 workflow mapping 直接引用。
- usage 字段不放在 output 里，由 `ComponentResult.usage` 承载。

## 6. 文件组织建议

新增组件类型建议使用：

```text
fast_agent/components/<component_type>/
  __init__.py
  schemas.py
  <provider>.py
  PROVIDER_DEVELOPMENT.md
```

如果组件类型很复杂，可以增加子模块，但不要一开始过度拆分。

## 7. 测试要求

新增组件类型至少需要：

- 一个组件单元测试，验证输入、输出、usage、错误处理。
- 如果会参与 workflow，增加一个合同测试，验证 WorkflowEngine 能串起来。
- 测试中优先使用真实轻量依赖或 mock transport，不要调用真实外部 API。

## 8. 注册方式

默认组件需要注册到：

```text
fast_agent/components/registry.py
```

非默认组件可以先不注册，但必须能通过 `ComponentRegistry.register()` 手动注册。

## 9. 给 Codex 的开发提示模板

后续让 Codex 新增组件类型时，可以使用这个提示：

```text
请先阅读 fast_agent/core/components/COMPONENT_DEVELOPMENT.md。
我要新增组件类型 <type>。
请先设计 input_schema/output_schema/config_schema，
再按 TDD 新增组件、测试和必要文档。
不要修改已有组件协议，除非明确说明兼容性影响。
```

## 10. 完成检查清单

- [ ] 新组件类型确实不能归入已有组件类型。
- [ ] schema 字段稳定且有扩展空间。
- [ ] metadata 中的 `(type, provider, version)` 唯一。
- [ ] `execute` 只通过 `ComponentResult` 返回结果。
- [ ] 可预期错误已转换为 `ComponentResult.failed`。
- [ ] 测试覆盖成功路径和关键失败路径。
- [ ] 如需默认启用，已加入 `build_default_registry()`。
