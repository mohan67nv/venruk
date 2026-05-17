"""Recommendation DTO serialization — no workspace/projection imports."""
from __future__ import annotations

from typing import Any


def enum_value(value: Any, *, default: str = "") -> str:
    if value is None:
        return default
    if hasattr(value, "value"):
        return str(value.value)
    text = str(value)
    if text.startswith("<") or "Recommendation(" in text or "GovernedRecommendation(" in text:
        return default
    return text


def recommendation_action_item(rec: Any, *, scan_id: str = "") -> dict[str, Any]:
    """Serialize GovernedRecommendation (or SpecialistRecommendation) for ViewDTO widgets."""
    inner = getattr(rec, "recommendation", rec)
    governance = getattr(rec, "governance", None)

    title = getattr(inner, "title", None)
    if not isinstance(title, str) or not title.strip():
        title = "Recommendation"

    finding_id = getattr(inner, "finding_id", "") or ""
    recommendation_id = getattr(
        inner,
        "recommendation_id",
        getattr(rec, "governed_id", ""),
    )
    fix_target = finding_id or recommendation_id
    command = f"venruk fix --scan {scan_id} --finding {fix_target}" if scan_id and fix_target else ""

    return {
        "title": title,
        "priority": enum_value(getattr(inner, "priority", None), default="medium"),
        "effort_band": enum_value(getattr(inner, "effort", None), default="medium"),
        "confidence": float(getattr(inner, "confidence", 0.75)),
        "severity": enum_value(getattr(inner, "severity", None), default="medium"),
        "rationale": getattr(governance, "reasoning", "") if governance else "",
        "recommendation_id": recommendation_id,
        "finding_id": finding_id,
        "command": command,
    }
