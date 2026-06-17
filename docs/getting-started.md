# Fast Agent 小白入门

这份文档假设你没有 Agent 平台开发经验，只想先把项目跑起来，并知道每一步在做什么。

## 1. 项目是什么

Fast Agent 是一个轻量级 workflow 平台内核。

你可以把它理解成：

```text
用 JSON 写一张流程图，
每个节点是一个组件，
WorkflowEngine 按边的映射把数据传给下一个节点，
最后得到 workflow 输出。
```

V0 已经包含这些组件：

- `prompt_template/jinja`：把变量渲染成 LLM messages。
- `rag/chroma`：从 Chroma 检索文档，并生成 citations。
- `llm/openai_compatible`：调用 OpenAI-compatible chat completions API。
- `input/system` 和 `output/system`：系统输入输出占位组件。

## 2. 安装依赖

在项目根目录执行：

```powershell
uv sync
```

如果你只想确认当前环境是否能运行测试，可以直接执行：

```powershell
uv run pytest -v
```

## 3. 启动 API

V0 的 API 只是一个很薄的壳，用来验证项目已经具备 API 入口。

```powershell
uv run uvicorn fast_agent.api.main:app --reload
```

启动后访问：

```text
http://127.0.0.1:8000/health
```

预期返回：

```json
{"status":"ok"}
```

## 4. 跑测试

全量测试：

```powershell
uv run pytest -v
```

只跑 API 合同测试：

```powershell
uv run pytest tests/contract/test_api_workflow_run.py -v
```

只跑 workflow 合同测试：

```powershell
uv run pytest tests/contract/test_rag_qa_workflow.py -v
```

只跑某个组件测试，例如 LLM：

```powershell
uv run pytest tests/unit/test_llm_component.py -v
```

## 5. 看懂一次 Workflow 执行

建议从这个文件开始：

```text
tests/contract/test_rag_qa_workflow.py
```

它构造了一条很小的 workflow：

```text
input.question
  -> build_prompt(prompt_template)
  -> answer_llm(fake llm)
  -> output.answer
```

这里没有真正调用外部 LLM，而是用 `FakeLLMComponent` 返回固定答案。这样测试可以稳定验证 WorkflowEngine、ComponentRegistry、mapping 和 usage 输出是否工作。

## 6. 看懂示例 JSON

示例文件：

```text
examples/rag_qa.workflow.json
```

它描述了一条更接近真实业务的流程：

```text
input.question
  -> retrieve_docs(rag/chroma)
  -> build_prompt(prompt_template/jinja)
  -> answer_llm(llm/openai_compatible)
  -> output.answer / output.citations / output.usage
```

验证 JSON 是否能解析：

```powershell
uv run python -c "import json; json.load(open('examples/rag_qa.workflow.json', encoding='utf-8')); print('ok')"
```

验证 JSON 是否符合当前 workflow 模型：

```powershell
uv run python -c "import json; from fast_agent.core.workflow.models import WorkflowDefinition; WorkflowDefinition.model_validate(json.load(open('examples/rag_qa.workflow.json', encoding='utf-8'))); print('model ok')"
```

## 7. 常见问题

### 为什么有 warning？

当前已知 warning 主要来自三类：

- Pydantic 提示 `SchemaBlock.schema` 名称与父类方法同名。
- Chroma 依赖链中的 OpenTelemetry 弃用提示。
- FastAPI TestClient 依赖链中的 Starlette 弃用提示。

这些 warning 不影响 V0 测试通过。

### 真实调用 LLM 前要准备什么？

`llm/openai_compatible` 需要：

```text
OPENAI_BASE_URL
OPENAI_API_KEY
```

示例 workflow 中使用的是：

```json
"base_url": "${OPENAI_BASE_URL}",
"api_key": "${OPENAI_API_KEY}"
```

`EnvSecretStore` 会把 `${...}` 形式的字符串解析为环境变量。

### 下一步怎么扩展？

新增组件类型前读：

```text
fast_agent/core/components/COMPONENT_DEVELOPMENT.md
```

新增 provider 前读：

```text
fast_agent/components/PROVIDER_DEVELOPMENT.md
fast_agent/components/<component_type>/PROVIDER_DEVELOPMENT.md
```
