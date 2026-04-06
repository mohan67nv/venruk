"""Anthropic Claude provider adapter (GA-10B)."""
from __future__ import annotations

import os
from typing import Any, Iterator

from venruk.copilot.providers.base import ModelProvider, ModelResponse, ProviderCapabilities


class AnthropicProvider(ModelProvider):
    def __init__(self, model: str = "claude-3-haiku-20240307") -> None:
        self._model = model
        self._api_key = os.getenv("ANTHROPIC_API_KEY", "")

    def complete(self, prompt: str, context: Any) -> ModelResponse:
        if not self._api_key:
            return ModelResponse(
                text="Anthropic provider unavailable: ANTHROPIC_API_KEY not set.",
                model_name=self._model,
            )
        try:
            from venruk.ai.providers import LocalProvider
            from venruk.copilot.providers.ai_adapter import AIProviderAdapter

            return AIProviderAdapter(LocalProvider(model=self._model), "anthropic").complete(prompt, context)
        except Exception as exc:
            return ModelResponse(text=f"Anthropic provider error: {exc}", model_name=self._model)

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider_id="anthropic",
            max_context=200_000,
            supports_streaming=True,
            cost_per_1k_tokens=0.015,
        )

    def stream(self, prompt: str, context: Any) -> Iterator[str]:
        resp = self.complete(prompt, context)
        yield resp.text
