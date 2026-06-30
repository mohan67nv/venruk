"""Face S5 Batch A — catalog widget DTO builders (Engineering hero + Security core)."""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from venruk.projections.models import WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace

# Catalog widget class name → stable slug (matches frontend registry).
CATALOG_WIDGET_SLUGS: dict[str, str] = {
    "EngineeringBriefWidget": "engineering-brief",
    "DecisionQueueWidget": "decision-queue",
    "RiskDeltaWidget": "risk-delta",
    "IndicatorStripWidget": "indicator-strip",
    "RecommendationListWidget": "recommendation-list",
    "TrendChartWidget": "trend-chart",
    "TechnicalDebtWidget": "technical-debt",
    "ArchitectureHealthWidget": "architecture-health",
    "BenchmarkWidget": "benchmark",
    "HotspotWidget": "hotspot",
    "EngineeringTimelineWidget": "engineering-timeline",
    "SecurityBriefWidget": "security-brief",
    "SecurityReachabilityWidget": "security-reachability",
    "RiskDistributionWidget": "risk-distribution",
    "DependencyRiskWidget": "dependency-risk",
    "SecretDetectionWidget": "secret-detection",
    "ExploitabilityWidget": "exploitability",
    "AttackSurfaceWidget": "attack-surface",
    "ComplianceWidget": "compliance",
    "ExecutiveSummaryWidget": "executive-summary",
    "ExecutiveKPIStripWidget": "executive-kpi-strip",
    "ExecutiveRiskPostureWidget": "executive-risk-posture",
    "ExecutiveDecisionsWidget": "executive-decisions",
    "FleetHealthWidget": "fleet-health",
    "PipelineHealthWidget": "pipeline-health",
    "DeploymentHealthWidget": "deployment-health",
    "RepositoryRankingWidget": "repository-ranking",
    "PortfolioTrendWidget": "portfolio-trend",
    "BenchmarkAgainstFleetWidget": "benchmark-against-fleet",
    "LanguageDistributionWidget": "language-distribution",
    "DependencyGraphWidget": "dependency-graph",
    "OwnershipWidget": "ownership",
    "StatusWidget": "status-gate",
    "MilestoneProgressWidget": "milestone-progress",
    "RecommendationCardWidget": "recommendation-card",
    "TrendSparklineWidget": "trend-sparkline",
    "PolicyViolationWidget": "policy-violation",
    "LicenseComplianceWidget": "license-compliance",
    "AuditTrailWidget": "audit-trail",
    "EvidenceTrailWidget": "evidence-trail",
    "VulnerabilityTrendWidget": "vulnerability-trend",
    "ConfidenceWidget": "confidence",
}

BATCH_A_ENGINEERING_ORDER: tuple[str, ...] = (
    "EngineeringBriefWidget",
    "DecisionQueueWidget",
    "RiskDeltaWidget",
    "IndicatorStripWidget",
    "RecommendationListWidget",
    "TrendChartWidget",
    "TechnicalDebtWidget",
    "ArchitectureHealthWidget",
    "BenchmarkWidget",
    "HotspotWidget",
    "EngineeringTimelineWidget",
)

BATCH_A_SECURITY_ORDER: tuple[str, ...] = (
    "SecurityBriefWidget",
    "SecurityReachabilityWidget",
    "RiskDistributionWidget",
    "DependencyRiskWidget",
    "SecretDetectionWidget",
    "ExploitabilityWidget",
    "AttackSurfaceWidget",
    "ComplianceWidget",
)

BATCH_A_EXECUTIVE_ORDER: tuple[str, ...] = (
    "ExecutiveSummaryWidget",
    "ExecutiveKPIStripWidget",
    "ExecutiveRiskPostureWidget",
    "ExecutiveDecisionsWidget",
)


def catalog_slug(catalog_name: str) -> str:
    from venruk.projections.widget_catalog import catalog_slug_for

    return catalog_slug_for(catalog_name)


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


def _engineering_brief_payload(projection: EngineeringProjection) -> dict[str, Any]:
    """Narrative stand-up brief — answers the 30-second benchmark without clicks."""
    ctx = projection.workspace
    eng = projection.intelligence.engineering
    brief = eng.get("engineering_brief", {})
    top_item = ctx.decision_items[0] if ctx.decision_items else {}
    # Use severity-sorted top item
    sorted_items = sorted(ctx.decision_items, key=_severity_rank)
    top_item = sorted_items[0] if sorted_items else {}
    top_decision = projection.decisions[0] if projection.decisions else {}
    top_option = (top_decision.get("options") or [{}])[0] if top_decision else {}

    if ctx.critical_count:
        opening = (
            f"This morning, {projection.repo_id} has {ctx.critical_count} critical "
            f"finding{'s' if ctx.critical_count != 1 else ''} that require immediate attention before release."
        )
        priority_reason = "Critical exposure can block release and widen blast radius if deferred."
    elif ctx.blocked_recommendations:
        opening = (
            f"Release readiness is blocked on {ctx.blocked_recommendations} governed "
            f"recommendation{'s' if ctx.blocked_recommendations != 1 else ''} — clear those first."
        )
        priority_reason = "Policy gates are holding the release window open."
    elif ctx.finding_count:
        opening = (
            f"{projection.repo_id} is in {ctx.health_status} health with {ctx.finding_count} open "
            f"findings — start with the highest-value item in the Decision Queue."
        )
        priority_reason = "Open findings still outweigh the current health grade."
    else:
        opening = (
            f"{projection.repo_id} looks clear after the latest scan — keep an eye on drift "
            f"and review the Decision Queue before the next release."
        )
        priority_reason = "No open findings; maintain readiness before the next change lands."

    why = (
        f"That matters because risk is {ctx.risk_classification} and repository health is "
        f"{ctx.grade} ({ctx.overall_score:.0f}/100)."
    )

    # Build a compact next-action label: "Fix <title> — effort XS · confidence high"
    top_title = top_item.get("title") or (top_option.get("title") if top_option else None) or ""
    finding_id = top_item.get("finding_id") or ""
    effort = str(top_item.get("effort_band") or "").upper() or "XS"
    conf_raw = float(top_item.get("confidence") or 0.9)
    confidence_label = "high" if conf_raw >= 0.85 else ("medium" if conf_raw >= 0.65 else "low")

    if top_title:
        next_action = f"Fix {top_title} — effort {effort} · confidence {confidence_label}"
    else:
        next_action = "Review the Decision Queue once new scan findings arrive."

    fix_command = str(top_item.get("command") or "")

    risk_delta = projection.intelligence.risk.get("risk_delta", {})
    introduced = int(risk_delta.get("introduced", 0) or 0)
    fixed = int(risk_delta.get("fixed", 0) or 0)
    regressed = int(risk_delta.get("regressed", 0) or 0)
    arch = eng.get("architecture_summary", {})
    series = projection.intelligence.risk.get("risk_trends", {}).get("series") or [
        {"at": projection.produced_at or "now", "value": ctx.overall_score}
    ]
    savings_hours = 0.0
    if top_option:
        cost = str(top_option.get("cost", ""))
        savings_match = re.search(r"(\d+(?:\.\d+)?)\s*h", cost)
        if savings_match:
            savings_hours = float(savings_match.group(1))

    if len(series) >= 2:
        try:
            prev_score = float(series[-2]["value"])
            curr_score = float(series[-1]["value"])
            health_delta_pct = round(curr_score - prev_score, 1)
        except (KeyError, TypeError, ValueError):
            health_delta_pct = 0.0
    elif introduced > fixed:
        health_delta_pct = round(-min((introduced - fixed) * 0.15, 8.0), 1)
    elif fixed > introduced:
        health_delta_pct = round(min((fixed - introduced) * 0.1, 5.0), 1)
    else:
        health_delta_pct = 0.0

    if health_delta_pct < 0:
        health_delta_label = f"↓ {health_delta_pct}% health since yesterday"
        health_delta_tone = "declining"
    elif health_delta_pct > 0:
        health_delta_label = f"↑ +{health_delta_pct}% health since yesterday"
        health_delta_tone = "improving"
    else:
        health_delta_label = "─ stable health since yesterday"
        health_delta_tone = "stable"

    new_findings_label = (
        f"+{ctx.critical_count} critical" if ctx.critical_count else f"+{introduced} new"
        if introduced
        else "No new findings"
    )
    architecture_label = (
        "Architecture stable"
        if str(arch.get("review_status", "none")).lower() in {"none", "approved", "stable", "pass"}
        else "Architecture review needed"
    )
    benchmark_label = "No regressions" if regressed == 0 else f"{regressed} regression{'s' if regressed != 1 else ''}"

    # body contains ONLY the supporting context lines — never next_action (it has its own bar)
    body = [why]

    # Time-aware kicker — produced_at carries the hour when the projection was built.
    kicker = "Engineering brief"
    try:
        from datetime import datetime, timezone
        ts = datetime.now(tz=timezone.utc)
        hour = ts.hour
        if 5 <= hour < 12:
            kicker = "Morning brief"
        elif 12 <= hour < 17:
            kicker = "Afternoon brief"
        elif 17 <= hour < 21:
            kicker = "Evening brief"
        else:
            kicker = "Night brief"
    except Exception:
        pass

    return {
        "dto_type": "EngineeringBriefDTO",
        "headline": opening,
        "body": body,
        "kicker": kicker,
        "narrative": " ".join([opening, why, next_action]),
        "next_action": next_action,
        "priority_reason": priority_reason,
        "fix_command": fix_command,
        "repo_id": projection.repo_id,
        "finding_count": ctx.finding_count,
        "health_status": ctx.health_status,
        "last_scan_at": projection.produced_at,
        "source": brief.get("source", "deterministic-v1"),
        "health_grade": ctx.grade,
        "health_score": round(ctx.overall_score, 1),
        "metrics_top": {
            "health_grade": ctx.grade,
            "health_score": round(ctx.overall_score, 1),
            "health_delta_label": health_delta_label,
            "health_delta_tone": health_delta_tone,
            "new_findings_label": new_findings_label,
            "architecture_label": architecture_label,
            "benchmark_label": benchmark_label,
        },
        "metrics_action": {
            "effort": effort,
            "effort_hours": _EFFORT_HOURS.get(effort.lower(), "~1h"),
            "savings_hours": savings_hours,
            "confidence_pct": round(conf_raw * 100),
            "evidence_sources": list(top_option.get("evidence") or [])[:3]
            or ["Trend analysis", "Risk model", "Historical repository behaviour"],
            "top_finding_title": top_title,
        },
    }


def _reachability_grade(reach: dict[str, Any]) -> str:
    coverage = float(reach.get("coverage_pct", 0.0) or 0.0)
    reachable = int(reach.get("reachable_findings", 0) or 0)
    if reachable > 0 and coverage >= 50:
        return "high"
    if reachable > 0:
        return "medium"
    return "low"


_SEVERITY_RANK: dict[str, int] = {
    "blocker": 0,
    "critical": 1,
    "high": 2,
    "medium": 3,
    "low": 4,
}

_EFFORT_HOURS: dict[str, str] = {
    "xs": "~30m",
    "s": "~1h",
    "m": "~1h",
    "medium": "~1h",
    "l": "~2–4h",
    "large": "~1–2d",
    "xl": "~3–5d",
}


def _severity_rank(item: dict[str, Any]) -> int:
    sev = str(item.get("severity", "medium")).lower()
    return _SEVERITY_RANK.get(sev, 3)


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


def _executive_headline(projection: EngineeringProjection) -> str:
    ctx = projection.workspace
    exec_sum = projection.intelligence.recommendations.get("executive_summary", {})
    grade = ctx.grade
    blocked = ctx.blocked_recommendations
    if blocked:
        return f"Release posture requires attention — {blocked} blocked item(s)"
    return exec_sum.get("headline") or f"Engineering health grade {grade} — overall score {ctx.overall_score:.0f}"


def build_executive_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    """Executive mode — business language, no CVE jargon (Face S6)."""
    ctx = projection.workspace
    risk = projection.intelligence.risk
    reach = risk.get("reachability_summary", {})
    decisions = list(ctx.decision_items[:3])
    momentum = projection.intelligence.engineering.get("engineering_momentum", {})

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "executive-summary",
            {
                "dto_type": "ExecutiveSummaryDTO",
                "headline": _executive_headline(projection),
                "body": [
                    f"{ctx.finding_count} open issues across the repository.",
                    f"Health: {ctx.health_status.replace('_', ' ')} · readiness {ctx.risk_classification}.",
                ],
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "executive-kpi-strip",
            {
                "dto_type": "ExecutiveKPIStripDTO",
                "grade": ctx.grade,
                "score": ctx.overall_score,
                "health_status": ctx.health_status,
                "blocked_items": ctx.blocked_recommendations,
                "approval_required": ctx.approval_required,
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "executive-risk-posture",
            {
                "dto_type": "ExecutiveRiskPostureDTO",
                "classification": ctx.risk_classification,
                "reachable_issues": reach.get("reachable_findings", 0),
                "total_issues": ctx.finding_count,
                "trend": momentum.get("trend", "stable"),
            },
        ),
        WidgetDTO(
            WidgetType.RECOMMENDATION,
            "executive-decisions",
            {
                "dto_type": "ExecutiveDecisionsDTO",
                "items": decisions,
                "count": len(decisions),
            },
        ),
    )


def build_security_widgets_from_projection(
    projection: EngineeringProjection,
) -> tuple[WidgetDTO, ...]:
    ctx = projection.workspace
    reach = projection.intelligence.risk.get("reachability_summary", {})
    high_critical = ctx.critical_count + ctx.high_count
    total_findings = ctx.finding_count

    return (
        WidgetDTO(
            WidgetType.SUMMARY,
            "security-brief",
            {
                "dto_type": "SecurityBriefDTO",
                "headline": f"Security posture — {ctx.critical_count} critical · {ctx.high_count} high",
                "body": [
                    f"{total_findings} total findings · {reach.get('reachable_findings', 0)} reachable.",
                    f"Risk classification: {ctx.risk_classification}.",
                ],
            },
        ),
        WidgetDTO(
            WidgetType.SUMMARY,
            "security-reachability",
            {
                "dto_type": "ReachabilityDTO",
                "grade": _reachability_grade(reach),
                **reach,
            },
        ),
        WidgetDTO(
            WidgetType.CHART,
            "risk-distribution",
            {
                "dto_type": "RiskDistributionDTO",
                "critical": ctx.critical_count,
                "high": ctx.high_count,
                "medium": max(0, ctx.finding_count - high_critical),
                "total": total_findings,
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "dependency-risk",
            {
                "dto_type": "DependencyRiskDTO",
                "count": ctx.dependency_finding_count,
                "severity": "critical" if ctx.dependency_finding_count and ctx.critical_count else "warn",
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "secret-detection",
            {
                "dto_type": "SecretDetectionDTO",
                "count": ctx.secret_finding_count,
                "blocked": ctx.blocked_recommendations,
            },
        ),
        WidgetDTO(
            WidgetType.KPI,
            "exploitability",
            {
                "dto_type": "ExploitabilityDTO",
                "high_risk_count": high_critical,
                "coverage_pct": reach.get("coverage_pct", 0.0),
            },
        ),
        WidgetDTO(
            WidgetType.RISK,
            "attack-surface",
            {
                "dto_type": "AttackSurfaceDTO",
                "security_findings": ctx.security_finding_count,
                "total_findings": total_findings,
                "risk_classification": ctx.risk_classification,
            },
        ),
        WidgetDTO(
            WidgetType.TABLE,
            "compliance",
            {
                "dto_type": "ComplianceDTO",
                "policy_results": ctx.policy_results_count,
                "blocked_policies": ctx.blocked_policies,
                "approval_required": ctx.approval_required,
            },
        ),
    )


def build_engineering_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_engineering_widgets_from_projection(build_engineering_projection(ws, intel))


def build_security_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_security_widgets_from_projection(build_engineering_projection(ws, intel))


def build_executive_widgets(
    ws: EngineeringWorkspace,
    intel: IntelligenceBundle,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.engineering_projection import build_engineering_projection

    return build_executive_widgets_from_projection(build_engineering_projection(ws, intel))
