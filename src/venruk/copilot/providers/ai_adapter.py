"""Bridge legacy AI providers to ModelProvider interface."""
from __future__ import annotations

from typing import Any

from venruk.copilot.providers.base import ModelProvider, ModelResponse, ProviderCapabilities


class AIProviderAdapter(ModelProvider):
    def __init__(self, provider: Any, provider_id: str = "adapter", offline: bool = False) -> None:
        self._provider = provider
        self._provider_id = provider_id
        self._offline = offline

    def complete(self, prompt: str, context: Any) -> ModelResponse:
        system = (
            "You are Venruk Engineering Copilot. Answer ONLY from provided evidence."
        )
        summary = getattr(context, "platform_summary", {})
        evidence_block = f"Evidence: {summary}\nRefs: {getattr(context, 'evidence_refs', [])}"
        text = self._provider.generate(prompt=prompt, system_prompt=f"{system}\n\n{evidence_block}")
        refs = tuple(getattr(context, "evidence_refs", []) or ())
        return ModelResponse(text=text, citations=refs, model_name=self._provider_id)

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(self._provider_id, 64000, False, 0.01, self._offline)
