"""Projection models — typed View DTOs and widgets (derived only)."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal

# ViewKind extends dashboard kinds + PR; DashboardKind remains alias for compat
class ViewKind(str, Enum):
    EXECUTIVE = "executive"
    ENGINEERING = "engineering"
    SECURITY = "security"
    PLATFORM = "platform"
    FLEET = "fleet"
    REPOSITORY = "repository"
    TRENDS = "trends"
    COMPLIANCE = "compliance"
    WORKFLOW = "workflow"
    BENCHMARKS = "benchmarks"
    POLICY = "policy"
    PULL_REQUEST = "pull_request"


class WidgetType(str, Enum):
    KPI = "kpi"
    TREND = "trend"
    CHART = "chart"
    RISK = "risk"
    SUMMARY = "summary"
    TABLE = "table"
    TIMELINE = "timeline"
    RECOMMENDATION = "recommendation"


@dataclass(frozen=True)
class WidgetDTO:
    type: WidgetType
    id: str
    data: dict[str, Any]
    # VDS Y33 — trust + evidence badges (optional; populated by AdaptiveCompositionEngine)
    trust_badge: Literal[
        "human_authored_reviewed",
        "human_authored_unreviewed",
        "ai_generated_reviewed",
        "ai_generated_unreviewed",
        "unknown",
    ] | None = None
    evidence_badge: Literal["high", "medium", "low", "none"] | None = None
    pinned: bool = False

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "type": self.id,
            "id": self.id,
            "widget_id": self.id,
            "widget_type": self.type.value,
            **self.data,
        }
        if self.trust_badge is not None:
            result["trust_badge"] = self.trust_badge
        if self.evidence_badge is not None:
            result["evidence_badge"] = self.evidence_badge
        if self.pinned:
            result["pinned"] = True
        return result


@dataclass(frozen=True)
class ViewDTO:
    kind: ViewKind
    title: str
    widgets: tuple[WidgetDTO, ...]
    density: str = "standard"

    def to_dict(self) -> dict[str, Any]:
        """Legacy dashboard-compatible shape for gradual migration."""
        legacy_widgets = []
        for w in self.widgets:
            payload = w.to_dict()
            legacy_widgets.append(payload)
        return {
            "kind": self.kind.value,
            "title": self.title,
            "density": self.density,
            "widgets": legacy_widgets,
        }

    def widget_index(self) -> dict[str, WidgetDTO]:
        return {w.id: w for w in self.widgets}

    def get_widget(self, widget_id: str) -> WidgetDTO | None:
        return self.widget_index().get(widget_id)

    def has_widget(self, widget_id: str) -> bool:
        return widget_id in self.widget_index()


# Backward-compatible alias
DashboardKind = ViewKind

# Legacy name used in tests
DashboardModel = ViewDTO
