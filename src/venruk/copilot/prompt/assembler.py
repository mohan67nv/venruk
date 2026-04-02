"""Prompt assembly with evidence injection (GA-10A)."""
from __future__ import annotations

from typing import Any


class PromptAssembler:
    SYSTEM = (
        "You are Venruk Engineering Copilot. Answer ONLY from provided evidence. "
        "If evidence is insufficient, say you have no evidence."
    )

    def assemble(self, context: Any) -> str:
        summary = getattr(context, "platform_summary", {})
        return (
            f"{self.SYSTEM}\n\n"
            f"Query: {context.query}\n"
            f"Intent: {context.intent}\n"
            f"Evidence: {summary}\n"
        )
