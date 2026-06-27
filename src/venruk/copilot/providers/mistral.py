"""Mistral provider adapter (GA-10B)."""
from __future__ import annotations

import os
from typing import Any

from venruk.copilot.providers.base import ModelProvider, ModelResponse, ProviderCapabilities


class MistralProvider(ModelProvider):
    def __init__(self, model: str = "mistral-small") -> None:
        self._model = model
        self._api_key = os.getenv("MISTRAL_API_KEY", "")

    def complete(self, prompt: str, context: Any) -> ModelResponse:
        if not self._api_key:
            return ModelResponse(text="Mistral provider unavailable.", model_name=self._model)
        try:
            from venruk.ai.providers import LocalProvider
            from venruk.copilot.providers.ai_adapter import AIProviderAdapter

            return AIProviderAdapter(LocalProvider(model=self._model), "mistral").complete(prompt, context)
        except Exception as exc:
            return ModelResponse(text=f"Mistral error: {exc}", model_name=self._model)

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider_id="mistral",
            max_context=32_000,
            supports_streaming=False,
            cost_per_1k_tokens=0.002,
            offline=False,
        )
