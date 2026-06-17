# Fast Agent V0 架构说明

这份文档解释 V0 的核心模块如何协作。

## 1. 总体结构

Fast Agent V0 的核心数据流是：

```text
WorkflowDefinition
  -> validate_workflow
  -> WorkflowEngine
  -> ComponentRegistry.resolve
  -> Component.execute
  -> RunState
  -> workflow outputs
```

也就是说，平台并不直接把业务逻辑写死在引擎里，而是通过组件协议把不同能力接进来。

## 2. Workflow JSON

Workflow JSON 是平台的复刻契约。

一个 workflow 至少包含：

- `schema_version`：JSON 格式版本。
- `id` / `name`：workflow 身份信息。
- `inputs` / `outputs`：输入输出 schema。
- `nodes`：组件节点。
- `edges`：节点之间的数据映射。

示例：

```json
{
  "from": "build_prompt",
  "to": "answer_llm",
  "mapping": {
    "messages": "$.nodes.build_prompt.outputs.messages"
  }
}
```

这表示：把 `build_prompt` 节点的输出 messages 传给 `answer_llm` 节点的输入 messages。

## 3. Component 协议

所有组件都继承 `BaseComponent`，并提供：

- `metadata`：组件类型、provider、版本、输入输出 schema、能力描述。
- `execute(input, config, context)`：组件执行入口。
- `ComponentResult`：统一成功/失败信封。

这样 WorkflowEngine 不需要知道具体组件内部如何实现，只需要：

```text
找到组件 -> 准备 input/config/context -> 调 execute -> 记录结果
```

## 4. ComponentRegistry

组件注册表使用三元组定位组件：

```text
(type, provider, version)
```

例如：

```text
("llm", "openai_compatible", "0.1.0")
("rag", "chroma", "0.1.0")
("prompt_template", "jinja", "0.1.0")
```

这种设计让同一种组件类型可以有多个 provider。比如未来可以新增：

```text
("llm", "anthropic", "0.1.0")
("rag", "milvus", "0.1.0")
("agent", "react", "0.1.0")
```

## 5. WorkflowEngine

WorkflowEngine 负责：

1. 校验 workflow。
2. 按拓扑顺序执行节点。
3. 使用 edge mapping 生成每个节点的 input。
4. 通过 ComponentRegistry 找到组件实现。
5. 调用组件 `execute`。
6. 把结果写入 RunState。
7. 根据 output edges 生成最终 outputs。

WorkflowEngine 只负责编排，不负责具体业务能力。

## 6. RunState

RunState 是一次 workflow 执行的状态快照。

它记录：

- workflow 输入。
- 每个节点的输入、输出、错误、usage、metadata。
- 最终输出。
- 全局错误列表。

`RunState.as_mapping_state()` 会把这些状态暴露给 mapping 系统，所以 workflow 可以写：

```text
$.nodes.answer_llm.outputs.message.content
$.nodes.answer_llm.usage
```

## 7. Stores

V0 里的 store 分为三类：

- SQLite store：保存 workflow、run、knowledge、document、chunk 元数据。
- ChromaVectorStore：保存和检索向量。
- EnvSecretStore：从环境变量解析密钥。

这些 store 会通过 `RunContext` 传给组件。

## 8. 默认组件

V0 默认注册：

- `input/system`
- `output/system`
- `prompt_template/jinja`
- `rag/chroma`
- `llm/openai_compatible`

默认注册入口：

```text
fast_agent/components/registry.py
```

## 9. 与 LangChain / LangGraph 的关系

V0 没有直接依赖 LangChain 或 LangGraph。

当前设计把平台契约放在自己的 JSON workflow 和组件协议上。未来可以把 LangChain 或 LangGraph 作为 provider 接入，例如：

```text
("agent", "langgraph", "0.1.0")
("rag", "langchain_retriever", "0.1.0")
```

这样不会让平台协议被某个外部框架绑定。
