# PromptTemplate Provider 开发规范

本文档说明如何给 `prompt_template` 组件新增 provider。

当前 V0 provider：

```text
prompt_template/jinja
```

## 1. 必须遵守的 PromptTemplate 协议

新增 PromptTemplate provider 必须使用：

```text
PROMPT_TEMPLATE_INPUT_SCHEMA
PROMPT_TEMPLATE_OUTPUT_SCHEMA
PROMPT_TEMPLATE_CONFIG_SCHEMA
```

这些 schema 定义在：

```text
fast_agent/components/prompt_template/schemas.py
```

## 2. 输入协议

核心输入：

- `question`：常见问答场景的问题。
- `documents`：RAG 检索结果。
- `variables`：额外模板变量。

当前 Jinja provider 的变量合并规则：

```text
variables 字段作为基础变量
input 顶层字段覆盖 variables 中同名字段
```

新增 provider 应尽量保持这个行为。

## 3. 输出协议

核心输出：

- `messages`：LLM chat messages。
- `rendered`：渲染后的完整文本。
- `variables_used`：模板中使用到的顶层变量名。

`messages` 至少包含一个 user message。存在 `system_prompt` 时，应先输出 system message。

## 4. 变量识别

不要用简单正则解析复杂模板语法。

例如 Jinja provider 使用 Jinja AST：

```python
environment.parse(template)
meta.find_undeclared_variables(parsed_template)
```

这样可以识别 `{% for document in documents %}` 中的 `documents`，同时避免把循环局部变量 `document` 当成外部输入。

## 5. 测试建议

新增 PromptTemplate provider 至少测试：

- system message + user message 输出。
- documents/question 渲染。
- `variables` 与顶层 input 的合并规则。
- `variables_used`。
- 模板块语法或 provider 特有语法。
