"""Bridge legacy AI providers to CopilotKernel (GA-10B)."""
from __future__ import annotations

from typing import Any

from venruk.copilot.providers.mock import ModelResponse


class AIProviderAdapter:
    """Wrap venruk.ai.providers to CopilotKernel provider interface."""

    def __init__(self, provider: Any) -> None:
        self._provider = provider

    def complete(self, prompt: str, context: Any) -> ModelResponse:
        summary = getattr(context, "platform_summary", {})
        system = (
            "You are Venruk Engineering Copilot. Answer ONLY from provided evidence. "
            "If evidence is insufficient, say you have no evidence."
        )
        evidence_block = f"Evidence summary: {summary}\nEvidence refs: {getattr(context, 'evidence_refs', [])}"
        text = self._provider.generate(prompt=prompt, system_prompt=f"{system}\n\n{evidence_block}")
        refs = tuple(getattr(context, "evidence_refs", []) or ())
        return ModelResponse(text=text, citations=refs)
