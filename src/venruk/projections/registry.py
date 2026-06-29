"""Dashboard tab and widget registration — extensibility without hardcoding."""

from __future__ import annotations

from dataclasses import dataclass

from venruk.projections.catalog import TAB_WIDGET_CATALOG, catalog_for_tab
from venruk.projections.face_modes import FACE_MODES, get_face_mode
from venruk.projections.face_modes import FACE_MODES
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
        for mode in FACE_MODES:
            self.register_tab(
                TabRegistration(mode.mode_id, mode.label, mode.view_kind, mode.order)
            )
        for tab_id, widgets in TAB_WIDGET_CATALOG.items():
            if get_face_mode(tab_id) is None:
                continue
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
