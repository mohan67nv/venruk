"""Dashboard tab and widget registration — extensibility without hardcoding."""

from __future__ import annotations

from dataclasses import dataclass

from venruk.projections.catalog import TAB_WIDGET_CATALOG, catalog_for_tab
from venruk.projections.models import ViewKind, WidgetType


@dataclass
class TabRegistration:
    id: str
    label: str
    view_kind: ViewKind
    order: int = 0


@dataclass
class WidgetRegistration:
    widget_type: WidgetType
    builder_id: str


class ProjectionRegistry:
    """Register future dashboard tabs and widget builders."""

    def __init__(self) -> None:
        self._tabs: dict[str, TabRegistration] = {}
        self._widgets: dict[str, WidgetRegistration] = {}
        self._seed_defaults()

    def _seed_defaults(self) -> None:
        defaults = [
            ("overview", "Overview", ViewKind.EXECUTIVE, 0),
            ("engineering", "Engineering", ViewKind.ENGINEERING, 1),
            ("security", "Security", ViewKind.SECURITY, 2),
            ("architecture", "Architecture", ViewKind.PLATFORM, 3),
            ("technical_debt", "Technical Debt", ViewKind.ENGINEERING, 4),
            ("repository", "Repository", ViewKind.REPOSITORY, 5),
            ("workflow", "Workflow", ViewKind.PULL_REQUEST, 6),
            ("benchmarks", "Benchmarks", ViewKind.TRENDS, 7),
            ("ai", "AI", ViewKind.EXECUTIVE, 8),
            ("insights", "Insights", ViewKind.TRENDS, 9),
        ]
        for tid, label, kind, order in defaults:
            self.register_tab(TabRegistration(tid, label, kind, order))
        for tab_id, widgets in TAB_WIDGET_CATALOG.items():
            for widget_type, builder_id in widgets:
                self.register_widget(WidgetRegistration(widget_type, f"{tab_id}:{builder_id}"))

    def widgets_for_tab(self, tab_id: str) -> tuple[WidgetRegistration, ...]:
        specs = catalog_for_tab(tab_id)
        return tuple(
            self._widgets[f"{tab_id}:{builder_id}"]
            for _, builder_id in specs
            if f"{tab_id}:{builder_id}" in self._widgets
        )

    def register_tab(self, tab: TabRegistration) -> None:
        self._tabs[tab.id] = tab

    def register_widget(self, reg: WidgetRegistration) -> None:
        self._widgets[reg.builder_id] = reg

    def tabs(self) -> tuple[TabRegistration, ...]:
        return tuple(sorted(self._tabs.values(), key=lambda t: t.order))


_REGISTRY = ProjectionRegistry()


def get_projection_registry() -> ProjectionRegistry:
    return _REGISTRY
