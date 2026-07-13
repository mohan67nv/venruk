"""Authoritative Face widget catalog — 65 widgets (WIDGETS.md SSOT, Face S8)."""
from __future__ import annotations

from venruk.projections.batch_a import CATALOG_WIDGET_SLUGS
from venruk.projections.batch_b import BATCH_B_CATALOG_SLUGS
from venruk.projections.batch_c import BATCH_C_CATALOG_SLUGS

BATCH_D_CATALOG_SLUGS: dict[str, str] = {
    "CorrelationWidget": "correlation",
    "RootCauseWidget": "root-cause",
    "BlastRadiusWidget": "blast-radius",
    "PredictionWidget": "prediction",
    "EvidenceWidget": "evidence",
    "SimilarIssueWidget": "similar-issue",
    "ExplainabilityWidget": "explainability",
    "ConfidenceBreakdownWidget": "confidence-breakdown",
    "SourceAttributionWidget": "source-attribution",
    "RecommendationImpactWidget": "recommendation-impact",
    "KPIWidget": "kpi-widget",
    "TimelineWidget": "timeline",
    "ReleaseReadinessWidget": "release-readiness",
    "TestCoverageWidget": "test-coverage",
    "CircularDependencyWidget": "circular-dependency",
    "LayerViolationWidget": "layer-violation",
    "ComplexityHeatmapWidget": "complexity-heatmap",
    "MutationTestingWidget": "mutation-testing",
    "DuplicationWidget": "duplication",
    "CodeSmellWidget": "code-smell",
    "MaintainabilityWidget": "maintainability",
    "ReliabilityWidget": "reliability",
    "BugDensityWidget": "bug-density",
    "LeadTimeWidget": "lead-time",
    "ChangeFailureWidget": "change-failure",
    "MTTRWidget": "mttr",
    "WorkflowEfficiencyWidget": "workflow-efficiency",
    "TeamHealthWidget": "team-health",
    "ReviewerLoadWidget": "reviewer-load",
    "ContributorWidget": "contributor",
    "BusFactorWidget": "bus-factor",
}

BATCH_D_WIDGETS: tuple[str, ...] = (
    "CorrelationWidget",
    "RootCauseWidget",
    "BlastRadiusWidget",
    "PredictionWidget",
    "EvidenceWidget",
    "SimilarIssueWidget",
    "ExplainabilityWidget",
    "ConfidenceBreakdownWidget",
    "SourceAttributionWidget",
    "RecommendationImpactWidget",
    "KPIWidget",
    "TimelineWidget",
    "ReleaseReadinessWidget",
    "TestCoverageWidget",
)

BATCH_D_BENCHMARKS_ORDER: tuple[str, ...] = (
    "BenchmarkWidget",
    "CorrelationWidget",
    "RootCauseWidget",
    "BlastRadiusWidget",
    "PredictionWidget",
    "EvidenceWidget",
    "SimilarIssueWidget",
    "ExplainabilityWidget",
    "ConfidenceWidget",
    "ConfidenceBreakdownWidget",
    "SourceAttributionWidget",
    "RecommendationImpactWidget",
    "BenchmarkAgainstFleetWidget",
    "KPIWidget",
)

BATCH_D_COMPLETION_WIDGETS: tuple[str, ...] = tuple(
    name for name in BATCH_D_CATALOG_SLUGS if name not in BATCH_D_WIDGETS
)

CANONICAL_CATALOG_SLUGS: dict[str, str] = {
    **CATALOG_WIDGET_SLUGS,
    **BATCH_B_CATALOG_SLUGS,
    **BATCH_C_CATALOG_SLUGS,
    **BATCH_D_CATALOG_SLUGS,
}

WIDGETS_MD_EXCLUDED: frozenset[str] = frozenset({"MutationTestingWidget", "ContributorWidget"})

CANONICAL_65_CLASS_NAMES: frozenset[str] = frozenset(
    name for name in CANONICAL_CATALOG_SLUGS if name not in WIDGETS_MD_EXCLUDED
)


def catalog_slug_for(class_name: str) -> str:
    return CANONICAL_CATALOG_SLUGS.get(class_name, class_name)


def canonical_widget_slugs() -> frozenset[str]:
    return frozenset(CANONICAL_CATALOG_SLUGS[name] for name in CANONICAL_65_CLASS_NAMES)
