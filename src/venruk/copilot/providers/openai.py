"""OpenAI provider adapter."""
from __future__ import annotations

import os
from typing import Any

from venruk.copilot.providers.base import ModelProvider, ModelResponse, ProviderCapabilities


class OpenAIProvider(ModelProvider):
    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self._model = model
        self._api_key = os.getenv("OPENAI_API_KEY", "")

    def complete(self, prompt: str, context: Any) -> ModelResponse:
        if not self._api_key:
            return ModelResponse(text="OpenAI provider unavailable: OPENAI_API_KEY not set.", model_name=self._model)
        try:
            from venruk.ai.providers import LocalProvider
            from venruk.copilot.providers.ai_adapter import AIProviderAdapter

            return AIProviderAdapter(LocalProvider(model=self._model), "openai").complete(prompt, context)
        except Exception as exc:
            return ModelResponse(text=f"OpenAI error: {exc}", model_name=self._model)

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(provider_id="openai", max_context=128_000, supports_streaming=True)
