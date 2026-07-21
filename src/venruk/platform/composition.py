"""Workspace composition — static mode selection over ProjectionBuilder (Face S1)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Protocol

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
    project_root: Path | None = None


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
            project_root=context.project_root,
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
            project_root=context.project_root,
        )
        widgets = tuple(self.compose(context))
        return ViewDTO(
            view_kind,
            projection.title,
            widgets,
            context.density.value,
        )


class ExperienceEngine:
    """
    Y33 — Applies intent boosts + personalization to a baseline widget list.

    Reordering contract:
    1. Pinned widgets (from UserPreferences) → top, marked pinned=True
    2. Intent-boosted widgets → promoted within the remaining list
    3. Dismissed widgets → removed
    4. Remaining widgets → original static order preserved

    This ensures the adaptive composition remains within the mode contract
    (same widget types, different priority) rather than hallucinating new widgets.
    """

    def apply(
        self,
        base: list[WidgetDTO],
        context: WorkspaceContext,
        intent_boost: list[str] | None = None,
        pinned: list[str] | None = None,
        dismissed: list[str] | None = None,
    ) -> list[WidgetDTO]:
        pinned_ids = set(pinned or [])
        dismissed_ids = set(dismissed or [])
        boost_ids = list(intent_boost or [])

        # Collect widgets by priority bucket
        pinned_widgets: list[WidgetDTO] = []
        boosted_widgets: list[WidgetDTO] = []
        normal_widgets: list[WidgetDTO] = []

        for w in base:
            if w.id in dismissed_ids:
                continue
            if w.id in pinned_ids:
                pinned_widgets.append(
                    WidgetDTO(type=w.type, id=w.id, data=w.data,
                              trust_badge=w.trust_badge, evidence_badge=w.evidence_badge,
                              pinned=True)
                )
            elif w.id in boost_ids:
                boosted_widgets.append(w)
            else:
                normal_widgets.append(w)

        # Sort boosted by boost_ids order (intent priority)
        boost_order = {slug: i for i, slug in enumerate(boost_ids)}
        boosted_widgets.sort(key=lambda w: boost_order.get(w.id, 999))

        return pinned_widgets + boosted_widgets + normal_widgets


class AdaptiveCompositionEngine:
    """
    Y33 — Intent-aware workspace composition (Business / Enterprise tier only).

    Composition pipeline:
    1. StaticModeComposition produces the baseline widget list for the mode.
    2. UserIntentClassifier classifies user intent from query + current mode.
    3. PersonalizationEngine loads the actor's pinned/dismissed preferences.
    4. ExperienceEngine applies intent boosts + personalization to reorder/filter widgets.

    The result is a personalised, intent-driven widget list within the same mode contract.
    """

    def __init__(self, builder: ProjectionBuilder | None = None) -> None:
        self._static = StaticModeComposition(builder)
        self._experience: ExperienceEngine | None = None  # injected after Y33 init

    def with_experience(self, engine: ExperienceEngine) -> AdaptiveCompositionEngine:
        self._experience = engine
        return self

    def compose(self, context: WorkspaceContext) -> list[WidgetDTO]:
        base = self._static.compose(context)
        if self._experience is not None:
            return self._experience.apply(base, context)
        return base

    def compose_personalized(
        self,
        context: WorkspaceContext,
        *,
        intent_boost: list[str] | None = None,
        pinned: list[str] | None = None,
        dismissed: list[str] | None = None,
    ) -> list[WidgetDTO]:
        """Public API — baseline compose + intent/personalization overlay (ENG-0305)."""
        base = self._static.compose(context)
        engine = self._experience or ExperienceEngine()
        return engine.apply(
            base,
            context,
            intent_boost=intent_boost,
            pinned=pinned,
            dismissed=dismissed,
        )

    def compose_view(self, context: WorkspaceContext) -> ViewDTO:
        widgets = tuple(self.compose(context))
        mode_id = context.mode_id
        view_kind = MODE_TO_VIEW_KIND.get(mode_id, ViewKind.ENGINEERING)
        projection = self._static._builder.build(
            context.workspace,
            context.intelligence,
            view_kind,
            density=context.density,
        )
        return ViewDTO(
            view_kind,
            projection.title,
            widgets,
            context.density.value,
        )
