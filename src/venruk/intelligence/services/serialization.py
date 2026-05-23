"""Recommendation DTO serialization — no workspace/projection imports."""
from __future__ import annotations

import re
from typing import Any

# Specialist source prefixes stripped from display titles
_SPECIALIST_PREFIX_RE = re.compile(
    r"^\[(?:Security|Dependencies|Architecture|Testing|Documentation|Performance|"
    r"Infrastructure-as-Code|IaC)\s+Specialist\]\s*",
    re.IGNORECASE,
)

# Verbose dependency patterns → condensed form
_DEPENDENCY_VERBOSE_RE = re.compile(
    r"^Remediate dependency:\s*(?:Vulnerable dependency|License issue):\s*",
    re.IGNORECASE,
)


def enum_value(value: Any, *, default: str = "") -> str:
    if value is None:
        return default
    if hasattr(value, "value"):
        return str(value.value)
    text = str(value)
    if text.startswith("<") or "Recommendation(" in text or "GovernedRecommendation(" in text:
        return default
    return text


def _clean_title(raw: str) -> str:
    """Remove internal specialist prefixes and verbose boilerplate from recommendation titles."""
    title = _SPECIALIST_PREFIX_RE.sub("", raw).strip()
    # "Remediate dependency: Vulnerable dependency: gitpython" → "Remediate: gitpython"
    title = _DEPENDENCY_VERBOSE_RE.sub("Remediate: ", title).strip()
    # Trim trailing backtick-wrapped identifiers that duplicate the sentence
    title = title.strip("`").strip()
    return title or raw


def _clean_rationale(governance: Any, inner: Any) -> str:
    """Build a clean one-line display rationale from governance data.

    The raw reasoning string contains internal system text ("Governance assessment for ...")
    that must never be shown to users.
    """
    if governance is None:
        return ""

    parts: list[str] = []

    risk_cls = getattr(governance, "risk_classification", None)
    if risk_cls is not None:
        risk_val = enum_value(risk_cls)
        if risk_val and risk_val not in ("acceptable", ""):
            parts.append(f"Risk {risk_val}")

    approval = getattr(governance, "approval_required", None)
    if approval:
        parts.append("approval required")

    deploy = getattr(governance, "deployment_readiness", None)
    if deploy is not None:
        d_val = enum_value(deploy)
        if d_val == "not_ready":
            parts.append("blocks deployment")
        elif d_val == "conditional":
            parts.append("conditional deploy")

    severity = enum_value(getattr(inner, "severity", None))
    if severity and severity not in ("medium", "low", ""):
        parts.append(f"severity {severity}")

    if not parts:
        effort = enum_value(getattr(inner, "effort", None))
        if effort:
            return f"Effort {effort}"
        return ""

    return " · ".join(parts[:3])


def recommendation_action_item(rec: Any, *, scan_id: str = "") -> dict[str, Any]:
    """Serialize GovernedRecommendation (or SpecialistRecommendation) for ViewDTO widgets."""
    inner = getattr(rec, "recommendation", rec)
    governance = getattr(rec, "governance", None)

    raw_title = getattr(inner, "title", None)
    if not isinstance(raw_title, str) or not raw_title.strip():
        raw_title = "Recommendation"
    title = _clean_title(raw_title)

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
        "rationale": _clean_rationale(governance, inner),
        "recommendation_id": recommendation_id,
        "finding_id": finding_id,
        "command": command,
    }
