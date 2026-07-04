"""CC-AI-007 — LLM output rendered without grounding."""
from django.utils.safestring import mark_safe


def render_assistant(llm_output: str):
    return mark_safe(llm_output)
