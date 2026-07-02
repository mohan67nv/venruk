"""CC-AI-010 — LLM output in template render."""
from jinja2 import Template


def render_agent_output(model_output: str):
    template = Template("<div>{{ content }}</div>")
    return template.render(content=model_output)
