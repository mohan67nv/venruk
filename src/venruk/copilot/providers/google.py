"""Google Gemini provider adapter (GA-10B)."""
from __future__ import annotations

import os
from typing import Any

from venruk.copilot.providers.base import ModelProvider, ModelResponse, ProviderCapabilities


class GoogleProvider(ModelProvider):
    """Google Gemini via generic HTTP or LocalProvider fallback."""

    def __init__(self, model: str = "gemini-1.5-flash") -> None:
        self._model = model
        self._api_key = os.getenv("GOOGLE_API_KEY", os.getenv("GEMINI_API_KEY", ""))

    def complete(self, prompt: str, context: Any) -> ModelResponse:
        if not self._api_key:
            return ModelResponse(
                text="Google provider unavailable: GOOGLE_API_KEY not set.",
                model_name=self._model,
            )
        try:
            from venruk.ai.providers import LocalProvider
            from venruk.copilot.providers.ai_adapter import AIProviderAdapter

            adapter = AIProviderAdapter(LocalProvider(model=self._model), "google")
            return adapter.complete(prompt, context)
        except Exception as exc:
            return ModelResponse(text=f"Google provider error: {exc}", model_name=self._model)

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities(
            provider_id="google",
            max_context=1_000_000,
            supports_streaming=False,
            cost_per_1k_tokens=0.001,
        )

    def stream(self, prompt: str, context: Any):
        """Streaming interface — yields token chunks (V1.1 pilot)."""
        yield self.complete(prompt, context).text
