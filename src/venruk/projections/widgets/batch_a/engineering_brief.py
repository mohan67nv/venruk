"""Engineering brief widget payload builders."""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace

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


def _projection_workspace(projection: EngineeringProjection) -> EngineeringWorkspace | None:
    """Resolve workspace model from projection when available."""
    from venruk.workspace.models import EngineeringWorkspace

    raw = getattr(projection, "source_workspace", None)
    if isinstance(raw, EngineeringWorkspace):
        return raw
    return None


def _engineering_brief_payload(projection: EngineeringProjection) -> dict[str, Any]:
    """Narrative stand-up brief — answers the 30-second benchmark without clicks."""
    try:
        from venruk.product.voice.narrative_engine import get_narrative_engine

        engine = get_narrative_engine()
        workspace = _projection_workspace(projection)
        if workspace is not None:
            brief_narrative = engine.generate_brief(workspace, projection=projection)
            if brief_narrative is not None and brief_narrative.is_grounded:
                rule_payload = _rule_based_brief_payload(projection)
                rule_payload["headline"] = brief_narrative.headline
                rule_payload["body"] = [brief_narrative.body] if brief_narrative.body else rule_payload["body"]
                rule_payload["narrative"] = brief_narrative.narrative
                rule_payload["source"] = brief_narrative.source
                return rule_payload
    except Exception:
        pass
    return _rule_based_brief_payload(projection)


def _rule_based_brief_payload(projection: EngineeringProjection) -> dict[str, Any]:
    """Rule-based Engineering Brief fallback — always available."""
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
            f"{projection.repo_id} has {ctx.critical_count} critical "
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
