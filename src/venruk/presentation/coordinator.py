"""ENG-0400 — Presentation Coordinator facade (Sprint 5)."""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.app.face_service import FaceService
from venruk.experience.coordinator import get_experience_coordinator
from venruk.platform.eng_capability_registry import EngCapabilityRegistry
from venruk.platform.tier_gate import TenantConfig, TierFeatureGate
from venruk.presentation.result import PresentationRenderResult
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.models import ViewKind, ViewDTO, WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace

_WIDGET_META_KEYS = frozenset(
    {
        "id",
        "widget_id",
        "type",
        "widget_type",
        "trust_badge",
        "evidence_badge",
        "pinned",
        "layout_zone",
    }
)


def _widgets_from_view_dict(view: dict[str, Any]) -> list[WidgetDTO]:
    widgets: list[WidgetDTO] = []
    for raw in view.get("widgets", []):
        wid = str(raw.get("id") or raw.get("widget_id") or "")
        if not wid:
            continue
        wtype_str = str(raw.get("widget_type", "summary"))
        try:
            wtype = WidgetType(wtype_str)
        except ValueError:
            wtype = WidgetType.SUMMARY
        data = {k: v for k, v in raw.items() if k not in _WIDGET_META_KEYS}
        widgets.append(
            WidgetDTO(
                type=wtype,
                id=wid,
                data=data,
                trust_badge=raw.get("trust_badge"),
                evidence_badge=raw.get("evidence_badge"),
                pinned=bool(raw.get("pinned", False)),
            )
        )
    return widgets


def _view_dict_from_dto(dto: ViewDTO) -> dict[str, Any]:
    return dto.to_dict()


class PresentationCoordinator:
    """
    Formal facade over FaceService rendering + Experience layout (ENG-0306).

    Production surfaces SHOULD render through PlatformCoreCoordinator.present()
    or this coordinator — not by calling FaceService directly for adaptive views.
    """

    ENG_ID = "ENG-0400"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        capability_registry: EngCapabilityRegistry | None = None,
        *,
        project_root: Path | str | None = None,
        face_service: FaceService | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._registry = capability_registry or core_coordinator.capability_registry
        self._root = Path(project_root or ".").resolve()
        self._face = face_service or FaceService()
        self._builder = ProjectionBuilder()
        self._gate = TierFeatureGate()
        self._register_presentation_capabilities()

    def _register_presentation_capabilities(self) -> None:
        from dataclasses import replace

        updates = {
            "ENG-0400": ("venruk.presentation.coordinator", "partial"),
            "ENG-0405": ("venruk.dashboard.web", "partial"),
            "ENG-0406": ("venruk.reports.generator", "partial"),
            "ENG-0407": ("venruk.dashboard.v1_routes", "partial"),
            "ENG-0409": ("venruk.integrations.ide_integration", "partial"),
            "ENG-0412": ("venruk.copilot.integrations.github", "partial"),
            "ENG-0414": ("venruk.reports.scan_report_renderer", "partial"),
            "ENG-0415": ("venruk.presentation.renderers.slack_teams", "partial"),
            "ENG-0416": ("venruk.presentation.renderers.wallboard", "partial"),
            "ENG-0417": ("venruk.presentation.renderers.mobile", "partial"),
        }
        for eng_id, (module, status) in updates.items():
            rec = self._registry.get(eng_id)
            self._registry.register(replace(rec, module=module, status=status))

    def render_view(
        self,
        workspace: EngineeringWorkspace,
        kind: ViewKind | str,
        *,
        intelligence: IntelligenceBundle | None = None,
        density: Density | str = Density.STANDARD,
        tenant: TenantConfig | None = None,
        query: str = "",
        actor: str = "anonymous",
        use_cache: bool = True,
        project_root: Path | None = None,
    ) -> PresentationRenderResult:
        """Render a workspace view with optional adaptive layout overlay."""
        tenant = tenant or TenantConfig()
        target = kind if isinstance(kind, ViewKind) else ViewKind(str(kind).strip().lower())
        density_enum = density if isinstance(density, Density) else Density(str(density).lower())

        view, cache_hit = self._face.render_view_with_cache_status(
            workspace,
            target,
            intelligence=intelligence,
            density=density_enum,
            use_cache=use_cache,
            tenant_id=tenant.tenant_id,
            tenant_config=tenant,
            project_root=project_root,
        )

        composition_strategy = (
            "adaptive" if self._gate.is_adaptive_composition(tenant) else "static"
        )
        layout_dict: dict[str, Any] | None = None
        session_id = ""
        reasoning_trace_id = ""

        if composition_strategy == "adaptive":
            experience = get_experience_coordinator(project_root=self._root).compose(
                workspace,
                mode_id=target.value,
                query=query,
                actor=actor,
                tenant=tenant,
                intelligence=intelligence,
                density=density_enum,
            )
            widgets = _widgets_from_view_dict(view)
            if widgets:
                dto = ViewDTO(
                    target,
                    str(view.get("title", target.value)),
                    tuple(widgets),
                    str(view.get("density", density_enum.value)),
                )
                laid_out = self._builder.apply_layout_spec(dto, experience.layout)
                view = _view_dict_from_dto(laid_out)
            layout_dict = experience.layout.to_dict()
            session_id = experience.session_id
            reasoning_trace_id = experience.reasoning_trace_id
            composition_strategy = experience.composition_strategy

        return PresentationRenderResult(
            view=view,
            composition_strategy=composition_strategy,
            cache_hit=cache_hit,
            layout=layout_dict,
            session_id=session_id,
            reasoning_trace_id=reasoning_trace_id,
        )

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_coordinator: PresentationCoordinator | None = None


def get_presentation_coordinator(
    *,
    project_root: Path | str | None = None,
) -> PresentationCoordinator:
    global _coordinator
    if _coordinator is None or project_root is not None:
        _coordinator = PresentationCoordinator(project_root=project_root)
    return _coordinator


def reset_presentation_coordinator() -> None:
    global _coordinator
    _coordinator = None
