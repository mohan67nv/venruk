"""Projection models — typed View DTOs and widgets (derived only)."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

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

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.id,
            "id": self.id,
            "widget_id": self.id,
            "widget_type": self.type.value,
            **self.data,
        }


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
