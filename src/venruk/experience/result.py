"""ENG-0300 — Experience compose result bundle (Sprint 4)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.experience.layout_engine import LayoutSpec

EXPERIENCE_RESULT_VERSION = "experience-result/1.0"


@dataclass(frozen=True)
class ExperienceComposeResult:
    """Immutable output of ExperienceCoordinator.compose()."""

    mode_id: str
    composition_strategy: str
    session_id: str
    intent: dict[str, Any]
    layout: LayoutSpec
    widget_ids: tuple[str, ...]
    widgets: tuple[dict[str, Any], ...]
    decision_queue: tuple[dict[str, Any], ...] = ()
    navigation: dict[str, Any] = field(default_factory=dict)
    personalization: dict[str, Any] = field(default_factory=dict)
    reasoning_trace_id: str = ""
    context_summary: dict[str, Any] = field(default_factory=dict)
    version: str = EXPERIENCE_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode_id": self.mode_id,
            "composition_strategy": self.composition_strategy,
            "session_id": self.session_id,
            "intent": self.intent,
            "layout": self.layout.to_dict(),
            "widget_ids": list(self.widget_ids),
            "widgets": list(self.widgets),
            "decision_queue": list(self.decision_queue),
            "navigation": self.navigation,
            "personalization": self.personalization,
            "reasoning_trace_id": self.reasoning_trace_id,
            "context_summary": self.context_summary,
            "version": self.version,
        }
