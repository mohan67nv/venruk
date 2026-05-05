"""Mock provider for deterministic tests."""
from __future__ import annotations

from typing import Any

from venruk.copilot.providers.base import ModelProvider, ModelResponse, ProviderCapabilities


class MockProvider(ModelProvider):
    def complete(self, prompt: str, context: Any) -> ModelResponse:
        summary = getattr(context, "platform_summary", {})
        if summary:
            return ModelResponse(
                text=f"Based on evidence for scan {summary.get('scan_id', '?')}: "
                f"{summary.get('finding_count', 0)} findings analyzed.",
                citations=tuple(getattr(context, "evidence_refs", []) or ()),
                model_name="mock",
            )
        return ModelResponse(text="Raw model output without evidence.", model_name="mock")

    def capabilities(self) -> ProviderCapabilities:
        return ProviderCapabilities("mock", 128000, False, 0.0, offline=True)
