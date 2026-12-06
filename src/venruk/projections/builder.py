"""Projection layer — View DTOs, widgets, and builder (presentation only)."""
from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, Any

from venruk.intelligence.services.serialization import recommendation_action_item
from venruk.projections.batch_a import (
    build_engineering_widgets_from_projection,
    build_security_widgets_from_projection,
)
from venruk.projections.batch_b import (
    build_executive_batch_b_widgets_from_projection,
    build_fleet_widgets_from_projection,
    build_platform_widgets_from_projection,
    build_repository_widgets_from_projection,
)
from venruk.projections.batch_d import build_benchmarks_widgets_from_projection
from venruk.projections.batch_c import (
    build_compliance_widgets_from_projection,
    build_trends_widgets_from_projection,
)
from venruk.projections.batch_workflow import build_workflow_widgets_from_projection
from venruk.projections.engineering_projection import EngineeringProjection, build_engineering_projection
from venruk.projections.models import ViewDTO, ViewKind, WidgetDTO, WidgetType
from venruk.workspace.models import (
    EngineeringWorkspace,
    FleetStatistics,
    HealthSnapshot,
    PortfolioSnapshot,
    RepositorySummary,
)
from venruk.workflow.models import Review

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle


class Density(str, Enum):
    SUMMARY = "summary"
    STANDARD = "standard"
    FORENSIC = "forensic"


class ProjectionBuilder:
    """Transform workspace + intelligence → typed View DTOs (derived, never persisted)."""

    def build_projection(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
    ) -> EngineeringProjection:
        """Produce immutable EngineeringProjection — SSOT for widget derivation."""
        return build_engineering_projection(workspace, intelligence)

    def build(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        kind: ViewKind,
        *,
        density: Density = Density.STANDARD,
        project_root: Path | None = None,
    ) -> ViewDTO:
        builders = {
            ViewKind.EXECUTIVE: self._executive,
            ViewKind.ENGINEERING: self._engineering,
            ViewKind.SECURITY: self._security,
            ViewKind.PLATFORM: self._platform,
            ViewKind.FLEET: self._fleet,
            ViewKind.REPOSITORY: self._repository,
            ViewKind.TRENDS: self._trends,
            ViewKind.BENCHMARKS: self._benchmarks,
            ViewKind.COMPLIANCE: self._compliance,
            ViewKind.WORKFLOW: self._workflow,
            ViewKind.POLICY: self._policy,
            ViewKind.PULL_REQUEST: self._pull_request,
        }
        fn = builders.get(kind, self._repository)
        if kind == ViewKind.REPOSITORY:
            return fn(workspace, intelligence, density=density, project_root=project_root)
        return fn(workspace, intelligence, density=density)

    def apply_layout_spec(
        self,
        view: ViewDTO,
        layout_spec: Any,
    ) -> ViewDTO:
        """Apply ENG-0306 layout zones to an existing view (Sprint 4)."""
        from venruk.experience.layout_engine import LayoutEngine

        engine = LayoutEngine()
        widgets = engine.apply(list(view.widgets), layout_spec)
        return ViewDTO(view.kind, view.title, tuple(widgets), view.density)

    def build_all(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        *,
        density: Density = Density.STANDARD,
    ) -> tuple[ViewDTO, ...]:
        return tuple(
            self.build(workspace, intelligence, kind, density=density)
            for kind in ViewKind
        )

    def _executive(
        self,
        ws: EngineeringWorkspace,
        intel: IntelligenceBundle,
        *,
        density: Density,
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.EXECUTIVE,
            "Executive Dashboard",
            build_executive_batch_b_widgets_from_projection(projection, ws),
            density.value,
        )

    def _engineering(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.ENGINEERING,
            "Engineering Dashboard",
            build_engineering_widgets_from_projection(projection),
            density.value,
        )

    def _security(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.SECURITY,
            "Security Dashboard",
            build_security_widgets_from_projection(projection),
            density.value,
        )

    def _platform(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.PLATFORM,
            "Platform Dashboard",
            build_platform_widgets_from_projection(projection, ws),
            density.value,
        )

    def _fleet(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.FLEET,
            "Fleet Dashboard",
            build_fleet_widgets_from_projection(projection, ws),
            density.value,
        )

    def _repository(
        self,
        ws: EngineeringWorkspace,
        intel: IntelligenceBundle,
        *,
        density: Density,
        project_root: Path | None = None,
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.REPOSITORY,
            "Repository Dashboard",
            build_repository_widgets_from_projection(
                projection, ws, project_root=project_root
            ),
            density.value,
        )

    def _trends(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.TRENDS,
            "Trends Dashboard",
            build_trends_widgets_from_projection(projection),
            density.value,
        )

    def _benchmarks(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.BENCHMARKS,
            "Benchmarks Dashboard",
            build_benchmarks_widgets_from_projection(projection, ws),
            density.value,
        )

    def _compliance(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.COMPLIANCE,
            "Compliance Dashboard",
            build_compliance_widgets_from_projection(projection),
            density.value,
        )

    def _workflow(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        projection = self.build_projection(ws, intel)
        return ViewDTO(
            ViewKind.WORKFLOW,
            "Workflow Dashboard",
            build_workflow_widgets_from_projection(projection, ws),
            density.value,
        )

    def _policy(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        return ViewDTO(
            ViewKind.POLICY,
            "Policy Dashboard",
            (
                WidgetDTO(WidgetType.TABLE, "policies", {"count": len(ws.policy_results)}),
                WidgetDTO(WidgetType.KPI, "approval_required", {"count": ws.health.approval_required}),
            ),
            density.value,
        )

    def _pull_request(
        self, ws: EngineeringWorkspace, intel: IntelligenceBundle, *, density: Density
    ) -> ViewDTO:
        from venruk.core.config import load_config

        max_comments = load_config().review_agent.max_comments
        decisions = [recommendation_action_item(r) for r in ws.recommendations[:max_comments]]
        return ViewDTO(
            ViewKind.PULL_REQUEST,
            "Pull Request Context",
            (
                WidgetDTO(
                    WidgetType.RECOMMENDATION,
                    "decision_queue",
                    {
                        "items": decisions,
                        "count": len(ws.recommendations),
                        "max_comments": max_comments,
                    },
                ),
                WidgetDTO(WidgetType.RISK, "top_risks", intel.risk.top_risks),
            ),
            density.value,
        )
