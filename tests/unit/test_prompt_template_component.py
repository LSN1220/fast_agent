from fast_agent.components.prompt_template.jinja import JinjaPromptTemplateComponent


def test_jinja_prompt_template_outputs_chat_messages():
    component = JinjaPromptTemplateComponent()

    result = component.execute(
        {"question": "What is X?", "documents": [{"content": "X is useful."}]},
        {
            "system_prompt": "You answer from context.",
            "template": "Context: {{ documents[0].content }}\nQuestion: {{ question }}",
            "output_format": "chat_messages",
        },
        None,
    )

    assert result.status == "succeeded"
    assert result.output["messages"][0]["role"] == "system"
    assert "X is useful" in result.output["messages"][1]["content"]
    assert result.output["variables_used"] == ["documents", "question"]
