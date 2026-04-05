"""Mock provider for deterministic offline copilot tests (GA-10A)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ModelResponse:
    text: str
    citations: tuple[str, ...] = ()


class MockProvider:
    def complete(self, prompt: str, context: Any) -> ModelResponse:
        summary = getattr(context, "platform_summary", {})
        if summary:
            return ModelResponse(
                text=f"Based on evidence for scan {summary.get('scan_id', '?')}: "
                f"{summary.get('finding_count', 0)} findings analyzed.",
                citations=tuple(getattr(context, "evidence_refs", [])),
            )
        return ModelResponse(text="I don't have evidence for this.", citations=())
