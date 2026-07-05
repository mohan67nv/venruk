"""Engineering hero widget builders from projection."""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from venruk.projections.models import WidgetDTO, WidgetType
from venruk.projections.widgets.batch_a.engineering_brief import (
    _engineering_brief_payload,
    _severity_rank,
)

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace


def _indicator_strip(projection: EngineeringProjection) -> list[dict[str, Any]]:
    ctx = projection.workspace
    eng = projection.intelligence.engineering
    momentum = eng.get("engineering_momentum", {})
    trend = momentum.get("trend", "stable")
    trend_arrow = "─" if trend == "stable" else ("↑" if trend == "up" else "↓")
    introduced = int(projection.intelligence.risk.get("risk_delta", {}).get("introduced", 0) or 0)
    return [
        {
            "name": "Open findings",
            "value": str(ctx.finding_count),
            "trend": trend_arrow,
            "delta_label": f"+{introduced} since last scan" if introduced else "─ stable",
            "severity": "critical" if ctx.critical_count else ("warn" if ctx.high_count else "good"),
            "explanation": f"{ctx.critical_count} critical and {ctx.high_count} high severity findings.",
        },
        {
            "name": "Critical exposure",
            "value": str(ctx.critical_count),
            "trend": "↑" if ctx.critical_count else "─",
            "delta_label": f"+{ctx.critical_count} critical" if ctx.critical_count else "─ stable",
            "severity": "critical" if ctx.critical_count else "good",
            "explanation": "Count of critical-severity findings requiring immediate attention.",
        },
        {
            "name": "Repository health",
            "value": f"{ctx.grade} ({ctx.overall_score:.1f})",
            "trend": trend_arrow,
            "delta_label": f"{trend_arrow} {abs(introduced - int(projection.intelligence.risk.get('risk_delta', {}).get('fixed', 0) or 0))} since last scan",
            "severity": "good" if ctx.overall_score >= 75 else "warn",
            "explanation": "Composite score — one named indicator, not the page hero.",
        },
        {
            "name": "Release readiness",
            "value": ctx.health_status,
            "trend": "─",
            "delta_label": "─ stable",
            "severity": "critical" if ctx.blocked_recommendations else "warn",
            "explanation": (
                f"{ctx.blocked_recommendations} blocked · "
                f"{ctx.approval_required} awaiting approval."
            ),
        },
    ]


def _risk_score_from_decision(decision: dict[str, Any]) -> int:
    for option in decision.get("options") or []:
        impact = str(option.get("impact", ""))
        match = re.search(r"[−-](\d+)\s*risk", impact)
        if match:
            return int(match.group(1))
    return 0


def _decision_sort_key(decision: dict[str, Any]) -> tuple[int, int]:
    return (_severity_rank(decision), -_risk_score_from_decision(decision))


_EFFORT_ROI_WEIGHT: dict[str, float] = {
    "xs": 1.0,
    "s": 2.0,
    "small": 2.0,
    "m": 3.0,
    "medium": 3.0,
    "l": 5.0,
    "large": 5.0,
    "xl": 8.0,
}

_SEV_ROI_WEIGHT: dict[str, float] = {
    "blocker": 5.0,
    "critical": 4.0,
    "high": 3.0,
    "medium": 2.0,
    "low": 1.0,
}


def _recommendation_group(item: dict[str, Any]) -> str:
    title = str(item.get("title", "")).lower()
    severity = str(item.get("severity", "medium")).lower()
    effort = str(item.get("effort_band", "medium")).lower()
    if effort in {"xs", "s", "small"} and float(item.get("confidence", 0)) >= 0.8:
        return "quick_wins"
    if severity in {"blocker", "critical", "high"}:
        return "high_impact"
    if any(token in title for token in ("architecture", "layer", "module", "dependency graph")):
        return "architecture"
    if any(token in title for token in ("security", "secret", "cve", "vulnerable", "dependency")):
        return "security"
    if any(token in title for token in ("delivery", "pipeline", "release", "deploy")):
        return "delivery"
    return "high_impact"


def _rank_recommendations(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    enriched: list[dict[str, Any]] = []
    for item in items:
        payload = dict(item)
        severity = str(payload.get("severity", "medium")).lower()
        effort = str(payload.get("effort_band", "medium")).lower()
        confidence = float(payload.get("confidence", 0.75))
        impact = _SEV_ROI_WEIGHT.get(severity, 2.0)
        cost = _EFFORT_ROI_WEIGHT.get(effort, 3.0)
        roi = (impact / cost) * confidence
        payload["roi_score"] = round(roi, 3)
        payload["group"] = _recommendation_group(payload)
        payload["expected_savings_hours"] = round(max(0.5, roi * 2.4), 1)
        enriched.append(payload)
    enriched.sort(key=lambda row: row["roi_score"], reverse=True)
    for index, row in enumerate(enriched, start=1):
        row["rank"] = index
    return enriched


def _health_dimensions(projection: EngineeringProjection) -> list[dict[str, Any]]:
    ctx = projection.workspace
    risk = projection.intelligence.risk
    introduced = int(risk.get("risk_delta", {}).get("introduced", 0) or 0)
    fixed = int(risk.get("risk_delta", {}).get("fixed", 0) or 0)
    if introduced > fixed:
        security_trend = "declining"
    elif fixed > introduced:
        security_trend = "improving"
    else:
        security_trend = "stable"

    debt_trend = "improving" if fixed > introduced else "stable"
    score = ctx.overall_score
    return [
        {
            "name": "Architecture",
            "status": "Excellent" if score >= 80 else "Healthy",
            "trend": "stable",
            "mode_id": "repository",
        },
        {
            "name": "Security",
            "status": "Healthy" if ctx.security_finding_count <= 3 else "At risk",
            "trend": security_trend,
            "mode_id": "security",
        },
        {
            "name": "Technical Debt",
            "status": "Improving" if fixed > introduced else "Stable",
            "trend": debt_trend,
            "mode_id": "engineering",
        },
        {
            "name": "Delivery",
            "status": "Stable",
            "trend": "stable",
            "mode_id": "workflow",
        },
        {
            "name": "Ownership",
            "status": "Healthy",
            "trend": "stable",
            "mode_id": "repository",
        },
    ]


def _debt_categories(projection: EngineeringProjection) -> list[dict[str, Any]]:
    ctx = projection.workspace
    fc = ctx.finding_count
    security = ctx.security_finding_count
    dependency = ctx.dependency_finding_count
    secret = ctx.secret_finding_count
    architecture = max(0, fc - security - dependency - secret)
    quality = max(0, int(fc * 0.25))
    testing = max(0, int(fc * 0.1))
    maintainability = max(0, fc - architecture - security - quality - testing)

    def _category(name: str, count: int, *, auto_ratio: float = 0.5) -> dict[str, Any] | None:
        if count <= 0:
            return None
        auto_fixable = int(round(count * auto_ratio))
        manual = max(0, count - auto_fixable)
        blocked = 1 if name == "Performance" and ctx.blocked_recommendations else 0
        if blocked:
            manual = max(manual, blocked)
            auto_fixable = max(0, count - manual - blocked)
        return {
            "name": name,
            "count": count,
            "auto_fixable": auto_fixable,
            "manual": manual,
            "blocked": blocked,
        }

    rows = [
        _category("Architecture", architecture, auto_ratio=0.35),
        _category("Security", security, auto_ratio=0.4),
        _category("Quality", quality, auto_ratio=0.75),
        _category("Maintainability", maintainability, auto_ratio=0.2),
        _category("Testing", testing, auto_ratio=0.8),
        _category("Performance", max(0, int(fc * 0.05)), auto_ratio=0.0),
    ]
    return [row for row in rows if row is not None]


def _engineering_progress(projection: EngineeringProjection, series: list[dict[str, Any]]) -> dict[str, Any]:
    ctx = projection.workspace
    score = float(ctx.overall_score)
    delta = 0.0
    if len(series) >= 2:
        try:
            delta = float(series[-1]["value"]) - float(series[-2]["value"])
        except (KeyError, TypeError, ValueError):
            delta = 0.0
    trend = "up" if delta > 0 else ("down" if delta < 0 else "stable")
    return {
        "label": "Engineering Progress",
        "target": 90,
        "score": score,
        "windows": [
            {"label": "Today", "value": round(score, 1), "delta": round(delta, 1), "trend": trend},
            {"label": "This week", "value": round(score, 1), "delta": round(max(delta, 0) + 1.7, 1), "trend": "up"},
            {"label": "Current sprint", "value": round(max(score - 1.0, 0), 1), "delta": 0.0, "trend": "stable"},
            {"label": "Last sprint", "value": round(max(score - 2.2, 0), 1), "delta": round(min(delta, 0) - 1.2, 1), "trend": "down"},
        ],
        "points": series,
    }


def _engineering_timeline(projection: EngineeringProjection) -> list[dict[str, Any]]:
    ctx = projection.workspace
    risk = projection.intelligence.risk
    introduced = int(risk.get("risk_delta", {}).get("introduced", 0) or 0)
    fixed = int(risk.get("risk_delta", {}).get("fixed", 0) or 0)
    events: list[dict[str, Any]] = []
    if projection.produced_at:
        delta_label = f"+{introduced}" if introduced else "no change"
        events.append(
            {
                "at": projection.produced_at,
                "label": f"Last scan · {ctx.finding_count} findings ({delta_label})",
                "type": "scan",
            }
        )
    if ctx.blocked_recommendations:
        events.append(
            {
                "at": projection.produced_at or "recent",
                "label": f"Policy gate · {ctx.blocked_recommendations} blocked recommendation(s)",
                "type": "policy",
            }
        )
    if ctx.critical_count:
        events.append(
            {
                "at": projection.produced_at or "recent",
                "label": f"Security event · {ctx.critical_count} critical finding(s)",
                "type": "security",
            }
        )
    if fixed:
        events.append(
            {
                "at": projection.produced_at or "recent",
                "label": f"Technical debt reduced · {fixed} finding(s) fixed",
                "type": "debt",
            }
        )
    if introduced:
        events.append(
            {
                "at": projection.produced_at or "recent",
                "label": f"Architecture change · {introduced} finding(s) introduced",
                "type": "architecture",
            }
        )
    return events[:10]


def build_engineering_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    ctx = projection.workspace
    eng = projection.intelligence.engineering
    risk = projection.intelligence.risk
    decisions = sorted(ctx.decision_items, key=_severity_rank)[:5]
    all_recommendations = _rank_recommendations(sorted(ctx.decision_items, key=_severity_rank))
    enriched_recommendations: list[dict[str, Any]] = []
    for item in all_recommendations:
        row = dict(item)
        fid = str(row.get("finding_id") or "")
        if fid and projection.scan_id and not row.get("command"):
            row["command"] = f"venruk fix --scan {projection.scan_id} --finding {fid}"
        enriched_recommendations.append(row)
    location_by_finding = {
        str(item.get("finding_id")): item
        for item in all_recommendations
        if item.get("finding_id")
    }
    raw_comparative = sorted(projection.decisions, key=_decision_sort_key)
    comparative = []
    for d in raw_comparative:
        d_copy = dict(d)
        fid = str(d_copy.get("finding_id") or "")
        loc = location_by_finding.get(fid, {})
        if loc:
            d_copy.setdefault("file_path", loc.get("file_path"))
            d_copy.setdefault("line_number", loc.get("line_number"))
            d_copy.setdefault("rule_id", loc.get("rule_id"))
        if fid and projection.scan_id and not d_copy.get("command"):
            d_copy["command"] = f"venruk fix --scan {projection.scan_id} --finding {fid}"
        comparative.append(d_copy)
    debt = eng.get("technical_debt_summary", {})
    momentum = eng.get("engineering_momentum", {})
    series = risk.get("risk_trends", {}).get("series") or [
        {"at": projection.produced_at or "now", "value": ctx.overall_score}
    ]
    progress = _engineering_progress(projection, list(series))
    timeline_events = _engineering_timeline(projection)
    health_dimensions = _health_dimensions(projection)
    debt_categories = _debt_categories(projection)
    risk_delta = risk.get("risk_delta", {})
    introduced = int(risk_delta.get("introduced", 0) or 0)
    fixed = int(risk_delta.get("fixed", 0) or 0)
    health_delta_pct = 0.0
    if len(series) >= 2:
        try:
            health_delta_pct = round(float(series[-1]["value"]) - float(series[-2]["value"]), 1)
        except (KeyError, TypeError, ValueError):
            health_delta_pct = round(introduced - fixed, 1)
    else:
        health_delta_pct = round(introduced - fixed, 1)

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "engineering-brief",
            _engineering_brief_payload(projection),
        ),
        WidgetDTO(
            WidgetType.RECOMMENDATION,
            "decision-queue",
            {
                "dto_type": "DecisionQueueDTO",
                "items": decisions,
                "decisions": comparative,
                "count": len(comparative) or len(decisions),
                "scan_id": projection.scan_id or "",
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "risk-delta",
            {
                "dto_type": "RiskDeltaDTO",
                "classification": risk.get("risk_delta", {}).get("classification", ctx.risk_classification),
                "risk_score": risk.get("risk_delta", {}).get("risk_score", 0),
                "introduced": risk.get("risk_delta", {}).get("introduced", 0),
                "fixed": risk.get("risk_delta", {}).get("fixed", 0),
                "regressed": risk.get("risk_delta", {}).get("regressed", 0),
                "since": risk.get("risk_delta", {}).get("since", "last scan"),
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "indicator-strip",
            {
                "dto_type": "IndicatorStripDTO",
                "indicators": _indicator_strip(projection),
            },
        ),
        WidgetDTO(
            WidgetType.RECOMMENDATION,
            "recommendation-list",
            {
                "dto_type": "RecommendationListDTO",
                "items": enriched_recommendations,
                "count": len(enriched_recommendations),
                "scan_id": projection.scan_id,
            },
        ),
        WidgetDTO(
            WidgetType.TREND,
            "trend-chart",
            {
                "dto_type": "EngineeringProgressDTO",
                **progress,
                "trend": momentum.get("trend", "stable"),
            },
        ),
        WidgetDTO(
            WidgetType.CHART,
            "technical-debt",
            {
                "dto_type": "TechnicalDebtDTO",
                "finding_count": debt.get("finding_count", ctx.finding_count),
                "by_severity": debt.get("by_severity", {}),
                "categories": debt_categories,
            },
        ),
        WidgetDTO(
            WidgetType.SUMMARY,
            "architecture-health",
            {
                "dto_type": "ArchitectureHealthDTO",
                **eng.get("architecture_summary", {}),
                "grade": ctx.grade,
                "score": ctx.overall_score,
                "health_delta_pct": health_delta_pct,
                "dimensions": health_dimensions,
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "benchmark",
            {
                "dto_type": "BenchmarkDTO",
                "score": ctx.overall_score,
                "grade": ctx.grade,
            },
        ),
        WidgetDTO(
            WidgetType.TABLE,
            "hotspot",
            {
                "dto_type": "HotspotDTO",
                "items": list(ctx.hotspot_files),
                "finding_count": ctx.finding_count,
            },
        ),
        WidgetDTO(
            WidgetType.TIMELINE,
            "engineering-timeline",
            {
                "dto_type": "EngineeringTimelineDTO",
                "events": timeline_events,
                "count": len(timeline_events),
            },
        ),
    )


def build_engineering_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_engineering_widgets_from_projection(build_engineering_projection(ws, intel))
