"""Prompt renderer."""
from __future__ import annotations

from venruk.copilot.prompt.models import PromptContext
from venruk.copilot.prompt.templates import get_template


def render_prompt(ctx: PromptContext) -> str:
    tmpl = get_template(ctx.intent)
    evidence_block = f"Evidence: {ctx.evidence.summary}\nRefs: {ctx.evidence.refs}"
    return (
        f"{tmpl.system_prompt}\n\n"
        f"Query: {ctx.query}\nIntent: {ctx.intent}\n"
        f"{evidence_block}\n"
        f"Skill hints: {ctx.skill_hints}"
    )
