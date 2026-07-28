"""ENG-0400 — Presentation render result bundle (Sprint 5)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

PRESENTATION_RESULT_VERSION = "presentation-result/1.0"


@dataclass(frozen=True)
class PresentationRenderResult:
    """Immutable output of PresentationCoordinator.render_view()."""

    view: dict[str, Any]
    composition_strategy: str
    cache_hit: bool = False
    layout: dict[str, Any] | None = None
    session_id: str = ""
    reasoning_trace_id: str = ""
    version: str = PRESENTATION_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "view": self.view,
            "composition_strategy": self.composition_strategy,
            "cache_hit": self.cache_hit,
            "session_id": self.session_id,
            "reasoning_trace_id": self.reasoning_trace_id,
            "version": self.version,
        }
        if self.layout is not None:
            payload["layout"] = self.layout
        return payload
