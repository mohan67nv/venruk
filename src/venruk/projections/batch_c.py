"""Face S7 Batch C — Compliance · Trends · Benchmarks modes."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from venruk.projections.batch_a import catalog_slug
from venruk.projections.models import WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.projections.engineering_projection import EngineeringProjection

BATCH_C_CATALOG_SLUGS: dict[str, str] = {
    "TrendSparklineWidget": "trend-sparkline",
    "PolicyViolationWidget": "policy-violation",
    "LicenseComplianceWidget": "license-compliance",
    "AuditTrailWidget": "audit-trail",
    "EvidenceTrailWidget": "evidence-trail",
    "VulnerabilityTrendWidget": "vulnerability-trend",
    "ConfidenceWidget": "confidence",
}

BATCH_C_COMPLIANCE_ORDER: tuple[str, ...] = (
    "ComplianceWidget",
    "PolicyViolationWidget",
    "LicenseComplianceWidget",
    "AuditTrailWidget",
    "EvidenceTrailWidget",
)

BATCH_C_TRENDS_ORDER: tuple[str, ...] = (
    "TrendChartWidget",
    "TrendSparklineWidget",
    "MilestoneProgressWidget",
    "VulnerabilityTrendWidget",
    "PortfolioTrendWidget",
)

BATCH_C_BENCHMARKS_ORDER: tuple[str, ...] = (
    "BenchmarkWidget",
    "BenchmarkAgainstFleetWidget",
    "ConfidenceWidget",
)


def _widget(catalog_name: str, wtype: WidgetType, data: dict[str, Any]) -> WidgetDTO:
    slug = BATCH_C_CATALOG_SLUGS.get(catalog_name) or catalog_slug(catalog_name)
    return WidgetDTO(wtype, slug, data)


def _trend_points(projection: EngineeringProjection, key: str = "risk") -> list[dict[str, Any]]:
    risk = projection.intelligence.risk
    series = risk.get("risk_trends", {}).get("series", [])
    if series:
        return list(series)
    eng = projection.intelligence.engineering.get("engineering_momentum", {})
    return list(eng.get("series", []))


def build_compliance_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.batch_a import build_security_widgets_from_projection

    ctx = projection.workspace
    compliance = next(
        (w for w in build_security_widgets_from_projection(projection) if w.id == "compliance"),
        None,
    )
    out: list[WidgetDTO] = []
    for name in BATCH_C_COMPLIANCE_ORDER:
        if name == "ComplianceWidget" and compliance:
            out.append(compliance)
        elif name == "PolicyViolationWidget":
            out.append(
                _widget(
                    name,
                    WidgetType.TABLE,
                    {
                        "dto_type": "PolicyViolationDTO",
                        "count": ctx.policy_results_count,
                        "blocked": ctx.blocked_policies,
                    },
                )
            )
        elif name == "LicenseComplianceWidget":
            out.append(
                _widget(
                    name,
                    WidgetType.KPI,
                    {
                        "dto_type": "LicenseComplianceDTO",
                        "dependency_findings": ctx.dependency_finding_count,
                        "blocked": ctx.blocked_policies,
                    },
                )
            )
        elif name == "AuditTrailWidget":
            out.append(
                _widget(
                    name,
                    WidgetType.TABLE,
                    {
                        "dto_type": "AuditTrailDTO",
                        "policy_results": ctx.policy_results_count,
                        "approval_required": ctx.approval_required,
                    },
                )
            )
        elif name == "EvidenceTrailWidget":
            out.append(
                _widget(
                    name,
                    WidgetType.TABLE,
                    {
                        "dto_type": "EvidenceTrailDTO",
                        "finding_count": ctx.finding_count,
                        "scan_id": projection.scan_id,
                    },
                )
            )
    return tuple(out)


def build_trends_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.batch_a import build_engineering_widgets_from_projection
    from venruk.projections.batch_b import milestone_progress_dto, portfolio_trend_dto

    eng = {w.id: w for w in build_engineering_widgets_from_projection(projection)}
    points = _trend_points(projection)
    out: list[WidgetDTO] = []
    for name in BATCH_C_TRENDS_ORDER:
        if name == "TrendChartWidget":
            w = eng.get("trend-chart")
            if w:
                out.append(w)
        elif name == "TrendSparklineWidget":
            out.append(
                _widget(
                    name,
                    WidgetType.TREND,
                    {
                        "dto_type": "TrendSeriesDTO",
                        "label": "Risk sparkline",
                        "points": points[-12:],
                    },
                )
            )
        elif name == "MilestoneProgressWidget":
            out.append(
                _widget(
                    name,
                    WidgetType.KPI,
                    milestone_progress_dto(projection),
                )
            )
        elif name == "VulnerabilityTrendWidget":
            ctx = projection.workspace
            out.append(
                _widget(
                    name,
                    WidgetType.TREND,
                    {
                        "dto_type": "VulnerabilityTrendDTO",
                        "points": points,
                        "critical": ctx.critical_count,
                        "high": ctx.high_count,
                    },
                )
            )
        elif name == "PortfolioTrendWidget":
            out.append(
                _widget(
                    name,
                    WidgetType.TREND,
                    portfolio_trend_dto(projection, projection.intelligence.risk),
                )
            )
    return tuple(out)


def build_benchmarks_widgets_from_projection(
    projection: EngineeringProjection,
    ws: Any,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.batch_a import build_engineering_widgets_from_projection
    from venruk.projections.batch_b import fleet_catalog_widget

    eng = {w.id: w for w in build_engineering_widgets_from_projection(projection)}
    out: list[WidgetDTO] = []
    for name in BATCH_C_BENCHMARKS_ORDER:
        if name == "BenchmarkWidget":
            w = eng.get("benchmark")
            if w:
                out.append(w)
        elif name == "BenchmarkAgainstFleetWidget":
            w = fleet_catalog_widget(name, projection, ws)
            if w:
                out.append(w)
        elif name == "ConfidenceWidget":
            rec = projection.intelligence.recommendations
            out.append(
                _widget(
                    name,
                    WidgetType.KPI,
                    {
                        "dto_type": "ConfidenceDTO",
                        "score": rec.get("confidence_summary", {}).get("average", 0.75),
                        "grade": projection.workspace.grade,
                    },
                )
            )
    return tuple(out)
