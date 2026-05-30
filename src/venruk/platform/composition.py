"""Workspace composition — static mode selection over ProjectionBuilder (Face S1)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from venruk.contracts.scan_report.v1 import ReportProfile
from venruk.intelligence.services.bundle import IntelligenceBundle
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.models import ViewDTO, ViewKind, WidgetDTO
from venruk.workspace.models import EngineeringWorkspace

from venruk.projections.batch_a import (
    BATCH_A_ENGINEERING_ORDER,
    BATCH_A_SECURITY_ORDER,
    catalog_slug,
)
from venruk.projections.batch_b import (
    BATCH_B_EXECUTIVE_ORDER,
    BATCH_B_FLEET_ORDER,
    BATCH_B_PLATFORM_ORDER,
    BATCH_B_REPOSITORY_ORDER,
)
from venruk.projections.batch_c import (
    BATCH_C_COMPLIANCE_ORDER,
    BATCH_C_TRENDS_ORDER,
)
from venruk.projections.batch_workflow import BATCH_WORKFLOW_ORDER
from venruk.projections.widget_catalog import BATCH_D_BENCHMARKS_ORDER

# Engineering mode widget counts per density (Face S5 — agreement §profile/density).
ENGINEERING_DENSITY_LIMITS: dict[Density, int] = {
    Density.SUMMARY: 4,
    Density.STANDARD: 8,
    Density.FORENSIC: len(BATCH_A_ENGINEERING_ORDER),
}

SECURITY_HERO_SLUGS: frozenset[str] = frozenset(
    {
        "security-brief",
        "security-reachability",
        "risk-distribution",
    }
)

SECURITY_DENSITY_LIMITS: dict[Density, int] = {
    Density.SUMMARY: len(SECURITY_HERO_SLUGS),
    Density.STANDARD: len(BATCH_A_SECURITY_ORDER),
    Density.FORENSIC: len(BATCH_A_SECURITY_ORDER),
}

EXECUTIVE_DENSITY_LIMITS: dict[Density, int] = {
    Density.SUMMARY: 4,
    Density.STANDARD: len(BATCH_B_EXECUTIVE_ORDER),
    Density.FORENSIC: len(BATCH_B_EXECUTIVE_ORDER),
}

LEGACY_WIDGET_ALIASES: dict[str, str] = {
    "ExecutiveSummaryWidget": "portfolio",
    "KPIWidget": "cto_score",
    "StatusWidget": "health_status",
    "FleetHealthWidget": "fleet_size",
    "MilestoneProgressWidget": "approval_required",
    "ComplianceWidget": "policy_results",
    "PortfolioTrendWidget": "risk_trends",
    "RecommendationCardWidget": "recommendations",
    "PipelineHealthWidget": "specialist_runs",
    "DeploymentHealthWidget": "policy_evaluations",
    "RepositoryRankingWidget": "repositories",
    "BenchmarkAgainstFleetWidget": "benchmark_score",
    "LanguageDistributionWidget": "active",
    "PolicyViolationWidget": "policy_results",
    "LicenseComplianceWidget": "blocked",
    "AuditTrailWidget": "policy_results",
    "EvidenceTrailWidget": "policy_results",
    "TrendSparklineWidget": "risk_trends",
    "VulnerabilityTrendWidget": "risk_trends",
    "ConfidenceWidget": "benchmark_score",
    "DependencyGraphWidget": "repo_id",
    "OwnershipWidget": "health",
    "EngineeringBriefWidget": "engineering-brief",
    "TrendChartWidget": "trend-chart",
    "TechnicalDebtWidget": "technical-debt",
    "HotspotWidget": "hotspot",
    "BenchmarkWidget": "benchmark",
}

MODE_TO_VIEW_KIND: dict[str, ViewKind] = {
    "engineering": ViewKind.ENGINEERING,
    "executive": ViewKind.EXECUTIVE,
    "security": ViewKind.SECURITY,
    "platform": ViewKind.PLATFORM,
    "fleet": ViewKind.FLEET,
    "repository": ViewKind.REPOSITORY,
    "compliance": ViewKind.COMPLIANCE,
    "workflow": ViewKind.WORKFLOW,
    "trends": ViewKind.TRENDS,
    "benchmarks": ViewKind.BENCHMARKS,
}

FACE_MODE_IDS: frozenset[str] = frozenset(MODE_TO_VIEW_KIND.keys())

PERSONA_ONLY_VIEW_KINDS: frozenset[ViewKind] = frozenset(
    {ViewKind.POLICY, ViewKind.PULL_REQUEST}
)


@dataclass(frozen=True)
class WorkspaceContext:
    mode_id: str
    workspace: EngineeringWorkspace
    intelligence: IntelligenceBundle
    profile: ReportProfile = ReportProfile.DEVELOPER
    density: Density = Density.STANDARD


class WorkspaceCompositionStrategy(Protocol):
    """Face (static) vs 2031 (adaptive) — same output contract."""

    def compose(self, context: WorkspaceContext) -> list[WidgetDTO]: ...


class StaticModeComposition:
    """
    Face Sprint implementation — fixed widget lists per mode.

    Wraps ProjectionBuilder: builds the full view projection, then selects
    and orders widgets per MODE_CONFIGS. Does not replace ProjectionBuilder.
    """

    MODE_CONFIGS: dict[str, tuple[str, ...]] = {
        "engineering": BATCH_A_ENGINEERING_ORDER,
        "executive": BATCH_B_EXECUTIVE_ORDER,
        "security": BATCH_A_SECURITY_ORDER,
        "platform": BATCH_B_PLATFORM_ORDER,
        "fleet": BATCH_B_FLEET_ORDER,
        "repository": BATCH_B_REPOSITORY_ORDER,
        "compliance": BATCH_C_COMPLIANCE_ORDER,
        "workflow": BATCH_WORKFLOW_ORDER,
        "trends": BATCH_C_TRENDS_ORDER,
        "benchmarks": BATCH_D_BENCHMARKS_ORDER,
    }

    def __init__(self, builder: ProjectionBuilder | None = None) -> None:
        self._builder = builder or ProjectionBuilder()

    def compose(self, context: WorkspaceContext) -> list[WidgetDTO]:
        mode_id = context.mode_id
        if mode_id not in self.MODE_CONFIGS:
            raise ValueError(f"Unknown Face mode: {mode_id}")

        view_kind = MODE_TO_VIEW_KIND[mode_id]
        projection = self._builder.build(
            context.workspace,
            context.intelligence,
            view_kind,
            density=context.density,
        )

        widget_ids = self.MODE_CONFIGS[mode_id]
        selected: list[WidgetDTO] = []
        for catalog_name in widget_ids:
            builder_id = catalog_slug(catalog_name)
            if not projection.has_widget(builder_id):
                builder_id = LEGACY_WIDGET_ALIASES.get(catalog_name, builder_id)
            widget = projection.get_widget(builder_id)
            if widget is not None:
                selected.append(widget)
        if mode_id == "engineering":
            limit = ENGINEERING_DENSITY_LIMITS.get(context.density, len(selected))
            selected = selected[:limit]
        elif mode_id == "security":
            limit = SECURITY_DENSITY_LIMITS.get(context.density, len(selected))
            selected = selected[:limit]
        elif mode_id == "executive":
            limit = EXECUTIVE_DENSITY_LIMITS.get(context.density, len(selected))
            selected = selected[:limit]
        return selected

    def compose_view(self, context: WorkspaceContext) -> ViewDTO:
        mode_id = context.mode_id
        view_kind = MODE_TO_VIEW_KIND[mode_id]
        projection = self._builder.build(
            context.workspace,
            context.intelligence,
            view_kind,
            density=context.density,
        )
        widgets = tuple(self.compose(context))
        return ViewDTO(
            view_kind,
            projection.title,
            widgets,
            context.density.value,
        )


class AdaptiveCompositionEngine:
    """
    2031 Y31 — intent-aware workspace composition (Business / Enterprise only).

    Placeholder delegates to StaticModeComposition until AdaptiveCompositionEngine
    intent routing lands in Y31.
    """

    def __init__(self, builder: ProjectionBuilder | None = None) -> None:
        self._static = StaticModeComposition(builder)

    def compose(self, context: WorkspaceContext) -> list[WidgetDTO]:
        return self._static.compose(context)

    def compose_view(self, context: WorkspaceContext) -> ViewDTO:
        return self._static.compose_view(context)
