"""Shared helpers for built-in engineering policies."""
from __future__ import annotations

from venruk.governance.models import (
    PolicyCategory,
    PolicyEvaluationResult,
    PolicyMetadata,
    PolicyPriority,
    PolicySeverity,
    PolicyVerdict,
)
from venruk.specialists.models import SpecialistRecommendation


def _severity_from_rec(rec: SpecialistRecommendation) -> PolicySeverity:
    return {
        "critical": PolicySeverity.CRITICAL,
        "high": PolicySeverity.HIGH,
        "medium": PolicySeverity.MEDIUM,
        "low": PolicySeverity.LOW,
        "info": PolicySeverity.INFO,
    }.get(rec.severity.lower(), PolicySeverity.MEDIUM)


def _verdict_for_severity(sev: PolicySeverity) -> PolicyVerdict:
    if sev in (PolicySeverity.CRITICAL, PolicySeverity.HIGH):
        return PolicyVerdict.REQUIRE_APPROVAL
    if sev == PolicySeverity.MEDIUM:
        return PolicyVerdict.WARN
    return PolicyVerdict.ALLOW


def build_policy_result(
    meta: PolicyMetadata,
    recommendation: SpecialistRecommendation,
    *,
    verdict: PolicyVerdict | None = None,
    reasoning: str | None = None,
    business_impact: str | None = None,
) -> PolicyEvaluationResult:
    sev = _severity_from_rec(recommendation)
    final_verdict = verdict or _verdict_for_severity(sev)
    ev = recommendation.evidence
    return PolicyEvaluationResult(
        policy_id=meta.identifier,
        policy_name=meta.name,
        verdict=final_verdict,
        reasoning=reasoning or (
            f"{meta.name} evaluated recommendation '{recommendation.title}' "
            f"from {recommendation.specialist_source}."
        ),
        evidence_summary=ev.explanation[:300],
        confidence=ev.confidence,
        business_impact=business_impact or ev.impact,
        category=meta.category,
    )


def _meta(
    identifier: str,
    name: str,
    category: PolicyCategory,
    specialists: tuple[str, ...],
    *,
    priority: PolicyPriority = PolicyPriority.P2,
    description: str = "",
) -> PolicyMetadata:
    return PolicyMetadata(
        identifier=identifier,
        name=name,
        description=description or f"{name} for enterprise governance",
        category=category,
        priority=priority,
        supported_specialists=specialists,
    )
