# Fast Agent

Fast Agent 是一个轻量级、JSON 驱动的 Agent Workflow Engine。

它的核心目标不是先做一个很重的 Agent 框架，而是先沉淀一套清晰的平台边界：

```text
Workflow JSON -> WorkflowEngine -> ComponentRegistry -> Component
```

V0 聚焦本地持久化 RAG QA workflow：

```text
input -> rag -> prompt_template -> llm -> output
```

## V0 能力范围

- 使用 JSON 描述一个完整 workflow。
- 使用组件协议统一 LLM、RAG、PromptTemplate 等能力。
- 使用 provider 机制支持同一组件类型的不同实现方式。
- 使用 SQLite 保存 workflow、run、knowledge、document、chunk 元数据。
- 使用 Chroma 做本地向量检索。
- 使用环境变量解析 LLM API Key。
- 提供一个最小 FastAPI app shell，方便后续扩展 API。

V0 暂不包含可视化编排器、权限系统、任务队列和生产级部署脚本。

## 快速启动

本项目使用 `uv` 管理依赖和运行命令。

```powershell
uv sync
uv run pytest -v
```

启动 API：

```powershell
uv run uvicorn fast_agent.api.main:app --reload
```

健康检查：

```powershell
uv run python -c "from fast_agent.api.main import create_app; app=create_app(); print(app.title)"
```

预期输出：

```text
Fast Agent
```

## 示例 Workflow

示例 workflow 位于：

```text
examples/rag_qa.workflow.json
```

示例知识文件位于：

```text
examples/knowledge/product.md
```

验证示例 JSON 是否可解析：

```powershell
uv run python -c "import json; json.load(open('examples/rag_qa.workflow.json', encoding='utf-8')); print('ok')"
```

## 项目结构

```text
fast_agent/
  api/                 FastAPI 薄壳
  components/          默认组件和 provider 实现
  core/
    components/        组件协议、组件注册表
    runtime/           运行上下文
    workflow/          Workflow JSON 模型、映射、校验、执行引擎
  knowledge/           文档加载、切分、hash embedding
  stores/              SQLite、Chroma、EnvSecretStore
examples/              示例 workflow 和知识文件
tests/                 单元测试和合同测试
docs/                  入门说明和架构说明
```

## 扩展入口

新增组件类型时，先读：

```text
fast_agent/core/components/COMPONENT_DEVELOPMENT.md
```

给已有组件类型新增 provider 时，先读：

```text
fast_agent/components/PROVIDER_DEVELOPMENT.md
fast_agent/components/<component_type>/PROVIDER_DEVELOPMENT.md
```

这些规范文档和协议接口放在相邻路径，目的是让后续使用 Codex 开发新组件或 provider 时，有稳定的上下文可读。

## 进一步阅读

- `docs/getting-started.md`：小白入门和启动说明。
- `docs/architecture.md`：V0 架构和数据流说明。
- `docs/superpowers/specs/2026-06-16-lightweight-agent-workflow-platform-design.md`：原始设计说明。
- `docs/superpowers/plans/2026-06-16-lightweight-agent-workflow-platform-v0.md`：V0 实施计划。
