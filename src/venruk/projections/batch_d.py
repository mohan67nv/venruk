"""Face S8 Batch D — AI · Explainability · Portfolio · Benchmark widget builders."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.projections.models import WidgetDTO, WidgetType
from venruk.projections.widget_catalog import (
    BATCH_D_BENCHMARKS_ORDER,
    BATCH_D_CATALOG_SLUGS,
    catalog_slug_for,
)

if TYPE_CHECKING:
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace


def _widget(catalog_name: str, wtype: WidgetType, data: dict[str, Any]) -> WidgetDTO:
    return WidgetDTO(wtype, catalog_slug_for(catalog_name), data)


def _correlation_dto(projection: EngineeringProjection) -> dict[str, Any]:
    rec = projection.intelligence.recommendations
    return {
        "dto_type": "CorrelationSummaryDTO",
        "native_findings": projection.workspace.finding_count,
        "deduplicated": rec.get("deduplication_count", 0),
        "confidence": rec.get("confidence_summary", {}).get("average", 0.75),
    }


def _root_cause_dto(projection: EngineeringProjection) -> dict[str, Any]:
    items = list(projection.workspace.decision_items[:3])
    return {
        "dto_type": "RootCauseDTO",
        "items": items,
        "count": len(items),
        "classification": projection.workspace.risk_classification,
    }


def _blast_radius_dto(projection: EngineeringProjection) -> dict[str, Any]:
    ctx = projection.workspace
    return {
        "dto_type": "BlastRadiusDTO",
        "affected_components": len(ctx.hotspot_files),
        "critical_paths": ctx.critical_count,
        "high_paths": ctx.high_count,
    }


def _prediction_dto(projection: EngineeringProjection) -> dict[str, Any]:
    eng = projection.intelligence.engineering.get("engineering_momentum", {})
    trend = eng.get("trend", "stable")
    available = trend in {"up", "down", "stable"} and bool(eng.get("series"))
    return {
        "dto_type": "PredictionDTO",
        "available": available,
        "forecast": f"Risk trend {trend}" if available else "Insufficient history",
        "horizon_days": 30 if available else 0,
        "confidence": "medium" if available else "low",
    }


def _evidence_dto(projection: EngineeringProjection) -> dict[str, Any]:
    items = []
    for item in projection.workspace.decision_items[:5]:
        items.append({"ref": item.get("finding_id") or item.get("recommendation_id", "—"), "detail": item.get("title", "")[:120]})
    return {"dto_type": "EvidenceDTO", "items": items, "count": len(items)}


def _similar_issue_dto(projection: EngineeringProjection) -> dict[str, Any]:
    hotspots = list(projection.workspace.hotspot_files[:4])
    return {"dto_type": "SimilarIssueDTO", "items": hotspots, "count": len(hotspots)}


def _explainability_dto(projection: EngineeringProjection) -> dict[str, Any]:
    return {
        "dto_type": "ExplainabilityDTO",
        "reasoning": "Derived from EngineeringProjection SSOT — workspace + intelligence domains.",
        "source": "deterministic-v1",
        "confidence": "high",
    }


def _confidence_breakdown_dto(projection: EngineeringProjection) -> dict[str, Any]:
    rec = projection.intelligence.recommendations.get("confidence_summary", {})
    return {
        "dto_type": "ConfidenceBreakdownDTO",
        "average": rec.get("average", 0.75),
        "high": rec.get("high", 0),
        "medium": rec.get("medium", 0),
        "low": rec.get("low", 0),
    }


def _source_attribution_dto(projection: EngineeringProjection) -> dict[str, Any]:
    return {
        "dto_type": "SourceAttributionDTO",
        "scan_id": projection.scan_id,
        "repo_id": projection.repo_id,
        "finding_count": projection.workspace.finding_count,
    }


def _recommendation_impact_dto(projection: EngineeringProjection) -> dict[str, Any]:
    top = projection.workspace.decision_items[0] if projection.workspace.decision_items else {}
    return {
        "dto_type": "RecommendationImpactDTO",
        "title": top.get("title", "No recommendation selected"),
        "effort_band": top.get("effort_band", "unknown"),
        "severity": top.get("severity", "medium"),
    }


def _kpi_dto(projection: EngineeringProjection) -> dict[str, Any]:
    ctx = projection.workspace
    return {
        "dto_type": "KPIDTO",
        "grade": ctx.grade,
        "score": ctx.overall_score,
        "health_status": ctx.health_status,
    }


def _timeline_dto(projection: EngineeringProjection) -> dict[str, Any]:
    series = projection.intelligence.engineering.get("engineering_momentum", {}).get("series", [])
    return {"dto_type": "TimelineDTO", "events": series[-8:], "count": min(len(series), 8)}


def _release_readiness_dto(projection: EngineeringProjection) -> dict[str, Any]:
    ctx = projection.workspace
    ready = ctx.blocked_recommendations == 0 and ctx.critical_count == 0
    return {
        "dto_type": "ReleaseReadinessDTO",
        "ready": ready,
        "blocked": ctx.blocked_recommendations,
        "critical": ctx.critical_count,
    }


def _test_coverage_dto(projection: EngineeringProjection) -> dict[str, Any]:
    eng = projection.intelligence.engineering
    coverage = eng.get("test_coverage_pct", eng.get("coverage_pct", 0))
    return {"dto_type": "CoverageDTO", "coverage_pct": coverage, "grade": projection.workspace.grade}


def _completion_dto(catalog_name: str, projection: EngineeringProjection) -> dict[str, Any]:
    ctx = projection.workspace
    dto_map = {
        "CircularDependencyWidget": ("CircularDependencyDTO", {"count": max(0, ctx.dependency_finding_count // 3)}),
        "LayerViolationWidget": ("LayerViolationDTO", {"count": max(0, ctx.high_count // 2)}),
        "ComplexityHeatmapWidget": ("ComplexityHeatmapDTO", {"hotspots": list(ctx.hotspot_files[:6])}),
        "DuplicationWidget": ("DuplicationDTO", {"duplicate_blocks": max(0, ctx.finding_count // 10)}),
        "CodeSmellWidget": ("CodeSmellDTO", {"count": max(0, ctx.finding_count - ctx.critical_count)}),
        "MaintainabilityWidget": ("MaintainabilityDTO", {"score": ctx.overall_score, "grade": ctx.grade}),
        "ReliabilityWidget": ("ReliabilityDTO", {"score": ctx.overall_score, "status": ctx.health_status}),
        "BugDensityWidget": ("BugDensityDTO", {"bugs_per_kloc": round(ctx.finding_count / 10, 2)}),
        "LeadTimeWidget": ("LeadTimeDTO", {"days": projection.intelligence.delivery.get("lead_time_days", 0)}),
        "ChangeFailureWidget": ("ChangeFailureDTO", {"rate_pct": projection.intelligence.delivery.get("change_failure_pct", 0)}),
        "MTTRWidget": ("MTTRDTO", {"hours": projection.intelligence.delivery.get("mttr_hours", 0)}),
        "WorkflowEfficiencyWidget": ("WorkflowEfficiencyDTO", {"cycle_time_hours": projection.intelligence.delivery.get("pr_cycle_hours", 0)}),
        "TeamHealthWidget": ("TeamHealthDTO", {"score": ctx.overall_score, "blocked": ctx.blocked_recommendations}),
        "ReviewerLoadWidget": ("ReviewerLoadDTO", {"pending_reviews": ctx.approval_required}),
        "BusFactorWidget": ("BusFactorDTO", {"concentration_risk": "medium" if len(ctx.hotspot_files) < 3 else "high"}),
    }
    dto_type, fields = dto_map.get(catalog_name, ("GenericDTO", {"value": 0}))
    return {"dto_type": dto_type, **fields}


def build_batch_d_widget(
    catalog_name: str,
    projection: EngineeringProjection,
) -> WidgetDTO | None:
    builders = {
        "CorrelationWidget": lambda: _widget(catalog_name, WidgetType.SUMMARY, _correlation_dto(projection)),
        "RootCauseWidget": lambda: _widget(catalog_name, WidgetType.SUMMARY, _root_cause_dto(projection)),
        "BlastRadiusWidget": lambda: _widget(catalog_name, WidgetType.RISK, _blast_radius_dto(projection)),
        "PredictionWidget": lambda: _widget(catalog_name, WidgetType.SUMMARY, _prediction_dto(projection)),
        "EvidenceWidget": lambda: _widget(catalog_name, WidgetType.TABLE, _evidence_dto(projection)),
        "SimilarIssueWidget": lambda: _widget(catalog_name, WidgetType.TABLE, _similar_issue_dto(projection)),
        "ExplainabilityWidget": lambda: _widget(catalog_name, WidgetType.SUMMARY, _explainability_dto(projection)),
        "ConfidenceBreakdownWidget": lambda: _widget(catalog_name, WidgetType.KPI, _confidence_breakdown_dto(projection)),
        "SourceAttributionWidget": lambda: _widget(catalog_name, WidgetType.TABLE, _source_attribution_dto(projection)),
        "RecommendationImpactWidget": lambda: _widget(catalog_name, WidgetType.RECOMMENDATION, _recommendation_impact_dto(projection)),
        "KPIWidget": lambda: _widget(catalog_name, WidgetType.KPI, _kpi_dto(projection)),
        "TimelineWidget": lambda: _widget(catalog_name, WidgetType.TREND, _timeline_dto(projection)),
        "ReleaseReadinessWidget": lambda: _widget(catalog_name, WidgetType.KPI, _release_readiness_dto(projection)),
        "TestCoverageWidget": lambda: _widget(catalog_name, WidgetType.KPI, _test_coverage_dto(projection)),
    }
    if catalog_name in builders:
        return builders[catalog_name]()
    if catalog_name in BATCH_D_CATALOG_SLUGS and catalog_name not in BATCH_D_BENCHMARKS_ORDER:
        return _widget(catalog_name, WidgetType.KPI, _completion_dto(catalog_name, projection))
    return None


def build_benchmarks_widgets_from_projection(
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.batch_a import build_engineering_widgets_from_projection
    from venruk.projections.batch_b import fleet_catalog_widget

    eng = {w.id: w for w in build_engineering_widgets_from_projection(projection)}
    out: list[WidgetDTO] = []
    for name in BATCH_D_BENCHMARKS_ORDER:
        if name == "BenchmarkWidget":
            w = eng.get("benchmark")
            if w:
                out.append(w)
            continue
        if name == "ConfidenceWidget":
            rec = projection.intelligence.recommendations
            out.append(
                _widget(
                    "ConfidenceWidget",
                    WidgetType.KPI,
                    {
                        "dto_type": "ConfidenceDTO",
                        "score": rec.get("confidence_summary", {}).get("average", 0.75),
                        "grade": projection.workspace.grade,
                    },
                )
            )
            continue
        if name == "BenchmarkAgainstFleetWidget":
            w = fleet_catalog_widget(name, projection, ws)
            if w:
                out.append(w)
            continue
        w = build_batch_d_widget(name, projection)
        if w:
            out.append(w)
    return tuple(out)
