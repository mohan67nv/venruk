"""Local offline provider adapter."""
from __future__ import annotations

from typing import Any

from venruk.copilot.providers.base import ModelProvider, ModelResponse, ProviderCapabilities


class LocalProvider(ModelProvider):
    def __init__(self, model: str = "local") -> None:
        self._model = model

    def complete(self, prompt: str, context: Any) -> ModelResponse:
        try:
            from venruk.ai.providers import LocalProvider as VenrukLocal
            from venruk.copilot.providers.ai_adapter import AIProviderAdapter

            return AIProviderAdapter(VenrukLocal(model=self._model), "local").complete(prompt, context)
        except Exception as exc:
            return ModelResponse(text=f"Local provider: {prompt[:200]}", model_name=self._model)

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(provider_id="local", max_context=8192, supports_streaming=False, offline=True)
