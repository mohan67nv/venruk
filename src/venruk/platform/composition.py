"""Workspace composition — static mode selection over ProjectionBuilder (Face S1)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from venruk.contracts.scan_report.v1 import ReportProfile
from venruk.intelligence.services.bundle import IntelligenceBundle
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.models import ViewDTO, ViewKind, WidgetDTO
from venruk.workspace.models import EngineeringWorkspace

# Catalog widget name → ProjectionBuilder widget id (selection layer only; builder unchanged).
WIDGET_CATALOG_ALIASES: dict[str, str] = {
    "EngineeringBriefWidget": "review_status",
    "DecisionQueueWidget": "recommendations",
    "RecommendationListWidget": "recommendations",
    "TrendChartWidget": "engineering_momentum",
    "TechnicalDebtWidget": "findings",
    "ArchitectureHealthWidget": "review_status",
    "BenchmarkWidget": "benchmark_score",
    "HotspotWidget": "findings",
    "ExecutiveSummaryWidget": "portfolio",
    "KPIWidget": "cto_score",
    "StatusWidget": "health_status",
    "FleetHealthWidget": "fleet_size",
    "MilestoneProgressWidget": "approval_required",
    "ComplianceWidget": "policy_results",
    "PortfolioTrendWidget": "risk_trends",
    "RecommendationCardWidget": "recommendations",
    "SecurityBriefWidget": "reachability",
    "SecurityReachabilityWidget": "reachability",
    "RiskDistributionWidget": "critical",
    "DependencyRiskWidget": "high",
    "SecretDetectionWidget": "blocked",
    "ExploitabilityWidget": "findings",
    "AttackSurfaceWidget": "risk",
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
}


MODE_TO_VIEW_KIND: dict[str, ViewKind] = {
    "engineering": ViewKind.ENGINEERING,
    "executive": ViewKind.EXECUTIVE,
    "security": ViewKind.SECURITY,
    "platform": ViewKind.PLATFORM,
    "fleet": ViewKind.FLEET,
    "repository": ViewKind.REPOSITORY,
    "compliance": ViewKind.COMPLIANCE,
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
        "engineering": (
            "EngineeringBriefWidget",
            "DecisionQueueWidget",
            "RecommendationListWidget",
            "TrendChartWidget",
            "TechnicalDebtWidget",
            "ArchitectureHealthWidget",
            "BenchmarkWidget",
            "HotspotWidget",
        ),
        "executive": (
            "ExecutiveSummaryWidget",
            "KPIWidget",
            "StatusWidget",
            "FleetHealthWidget",
            "MilestoneProgressWidget",
            "ComplianceWidget",
            "PortfolioTrendWidget",
            "RecommendationCardWidget",
        ),
        "security": (
            "SecurityBriefWidget",
            "SecurityReachabilityWidget",
            "RiskDistributionWidget",
            "DependencyRiskWidget",
            "SecretDetectionWidget",
            "ExploitabilityWidget",
            "AttackSurfaceWidget",
            "ComplianceWidget",
        ),
        "platform": (
            "FleetHealthWidget",
            "PipelineHealthWidget",
            "DeploymentHealthWidget",
            "RepositoryRankingWidget",
            "ComplianceWidget",
            "PortfolioTrendWidget",
        ),
        "fleet": (
            "FleetHealthWidget",
            "RepositoryRankingWidget",
            "PortfolioTrendWidget",
            "BenchmarkAgainstFleetWidget",
            "LanguageDistributionWidget",
        ),
        "repository": (
            "EngineeringBriefWidget",
            "HotspotWidget",
            "DependencyGraphWidget",
            "OwnershipWidget",
            "TrendChartWidget",
            "TechnicalDebtWidget",
        ),
        "compliance": (
            "ComplianceWidget",
            "PolicyViolationWidget",
            "LicenseComplianceWidget",
            "AuditTrailWidget",
            "EvidenceTrailWidget",
        ),
        "trends": (
            "TrendChartWidget",
            "TrendSparklineWidget",
            "MilestoneProgressWidget",
            "VulnerabilityTrendWidget",
            "PortfolioTrendWidget",
        ),
        "benchmarks": (
            "BenchmarkWidget",
            "BenchmarkAgainstFleetWidget",
            "ConfidenceWidget",
        ),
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
        seen_builder_ids: set[str] = set()
        for catalog_name in widget_ids:
            builder_id = WIDGET_CATALOG_ALIASES.get(catalog_name, catalog_name)
            if not projection.has_widget(builder_id):
                continue
            if builder_id in seen_builder_ids:
                continue
            widget = projection.get_widget(builder_id)
            if widget is not None:
                selected.append(widget)
                seen_builder_ids.add(builder_id)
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
