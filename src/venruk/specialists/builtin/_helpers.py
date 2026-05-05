"""Shared helpers for built-in specialists."""
from __future__ import annotations

from venruk.core.models import Finding, Severity
from venruk.specialists.models import (
    RecommendationEffort,
    RecommendationEvidence,
    RecommendationPriority,
    SpecialistRecommendation,
    build_recommendation_id,
)


def _priority_from_severity(severity: Severity) -> RecommendationPriority:
    return {
        Severity.CRITICAL: RecommendationPriority.P0,
        Severity.HIGH: RecommendationPriority.P1,
        Severity.MEDIUM: RecommendationPriority.P2,
        Severity.LOW: RecommendationPriority.P3,
        Severity.INFO: RecommendationPriority.P3,
    }[severity]


def _effort_from_severity(severity: Severity) -> RecommendationEffort:
    return {
        Severity.CRITICAL: RecommendationEffort.MEDIUM,
        Severity.HIGH: RecommendationEffort.SMALL,
        Severity.MEDIUM: RecommendationEffort.SMALL,
        Severity.LOW: RecommendationEffort.TRIVIAL,
        Severity.INFO: RecommendationEffort.TRIVIAL,
    }[severity]


def build_recommendation(
    *,
    specialist_id: str,
    specialist_name: str,
    finding: Finding,
    evidence: RecommendationEvidence,
    title: str | None = None,
    impact: str | None = None,
    remediation: str | None = None,
    affected: tuple[str, ...] | None = None,
) -> SpecialistRecommendation:
    rec_title = title or f"[{specialist_name}] {finding.title}"
    merged_evidence = RecommendationEvidence(
        items=evidence.items,
        confidence=evidence.confidence,
        files=evidence.files,
        rules=evidence.rules,
        explanation=evidence.explanation,
        impact=impact or evidence.impact,
        remediation=remediation or evidence.remediation,
    )
    component = affected or (finding.location.file_path,)
    return SpecialistRecommendation(
        recommendation_id=build_recommendation_id(
            specialist_id, finding.id, finding.rule_id
        ),
        title=rec_title,
        severity=finding.severity.value,
        priority=_priority_from_severity(finding.severity),
        effort=_effort_from_severity(finding.severity),
        confidence=evidence.confidence,
        affected_components=component,
        specialist_source=specialist_id,
        evidence=merged_evidence,
        finding_id=finding.id,
    )
