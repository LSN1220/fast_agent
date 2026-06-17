# RAG Provider 开发规范

本文档说明如何给 `rag` 组件新增 provider。

当前 V0 provider：

```text
rag/chroma
```

## 1. 必须遵守的 RAG 协议

新增 RAG provider 必须使用：

```text
RAG_INPUT_SCHEMA
RAG_OUTPUT_SCHEMA
RAG_CONFIG_SCHEMA
```

这些 schema 定义在：

```text
fast_agent/components/rag/schemas.py
```

## 2. 输入协议

核心输入：

- `query`：必填，检索查询。
- `knowledge_base_ids`：知识库范围，V0 可先保留不完整实现。
- `top_k`：返回数量。
- `filters`：元数据过滤条件。
- `retrieval_mode`：检索模式预留字段。
- `score_threshold`：分数阈值预留字段。
- `rerank`：重排配置预留字段。
- `include_metadata`：是否包含 metadata。
- `include_content`：是否包含 content。
- `provider_options`：provider-specific 扩展字段。

## 3. 输出协议

核心输出：

- `query`：原查询。
- `documents`：检索到的文档片段。
- `citations`：引用信息。

检索统计放在：

```python
ComponentResult.usage
```

例如：

```python
usage={"retrieval_count": len(documents), "rerank_count": 0}
```

## 4. context.stores 约定

RAG provider 通常从 `context.stores` 获取依赖：

```python
embeddings = context.stores["embeddings"]
vector_store = context.stores["vectors"]
```

新增 provider 时，不要在组件内部硬编码全局单例。依赖应由外部通过 `RunContext` 注入。

## 5. 文档与引用格式

document 建议至少包含：

- `id`
- `content`
- `score`
- `metadata`
- `source`

citation 建议至少包含：

- `document_id`
- `source`
- `span`
- `quote`
- `metadata`

这样后续 UI 或 API 能直接展示引用来源。

## 6. 测试建议

新增 RAG provider 至少测试：

- upsert 或索引准备。
- query 检索。
- `top_k`。
- `filters`。
- documents 输出结构。
- citations 输出结构。
- usage 输出。

如果外部向量库很重，测试中可以用本地轻量实例或 fake store，但至少要有一个合同测试验证组件协议。
