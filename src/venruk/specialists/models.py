"""Specialist analysis domain models — Phase 5 Layer 1."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any

from venruk.platform import (
    PlatformConfidence,
    PlatformLifecycle,
    PlatformProvenance,
    PlatformScope,
    PlatformVersion,
    generate_id,
)

SPECIALIST_API_VERSION = "specialist/1.0"


class RecommendationPriority(str, Enum):
    P0 = "p0"
    P1 = "p1"
    P2 = "p2"
    P3 = "p3"


class RecommendationEffort(str, Enum):
    TRIVIAL = "trivial"  # < 30 min
    SMALL = "small"  # 30 min – 2 h
    MEDIUM = "medium"  # 2 h – 1 day
    LARGE = "large"  # 1+ days


@dataclass(frozen=True)
class SpecialistMetadata:
    """Registration metadata for a deterministic specialist."""

    identifier: str
    name: str
    supported_finding_types: tuple[str, ...]
    supported_languages: tuple[str, ...] = ()
    supported_ecosystems: tuple[str, ...] = ()
    confidence_model: str = "deterministic-rule"
    evidence_requirements: tuple[str, ...] = ("file_location", "rule_id", "finding_id")

    def to_dict(self) -> dict[str, Any]:
        return {
            "identifier": self.identifier,
            "name": self.name,
            "supported_finding_types": list(self.supported_finding_types),
            "supported_languages": list(self.supported_languages),
            "supported_ecosystems": list(self.supported_ecosystems),
            "confidence_model": self.confidence_model,
            "evidence_requirements": list(self.evidence_requirements),
        }


@dataclass(frozen=True)
class EvidenceItem:
    """Single piece of structured evidence."""

    kind: str
    ref: str
    detail: str = ""

    def to_dict(self) -> dict[str, str]:
        return {"kind": self.kind, "ref": self.ref, "detail": self.detail}


@dataclass(frozen=True)
class RecommendationEvidence:
    """Structured evidence bundle — no free-text-only recommendations."""

    items: tuple[EvidenceItem, ...]
    confidence: float
    files: tuple[str, ...]
    rules: tuple[str, ...]
    explanation: str
    impact: str
    remediation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "items": [i.to_dict() for i in self.items],
            "confidence": self.confidence,
            "files": list(self.files),
            "rules": list(self.rules),
            "explanation": self.explanation,
            "impact": self.impact,
            "remediation": self.remediation,
        }


@dataclass(frozen=True)
class SpecialistRecommendation:
    """Structured engineering recommendation from a specialist."""

    recommendation_id: str
    title: str
    severity: str
    priority: RecommendationPriority
    effort: RecommendationEffort
    confidence: float
    affected_components: tuple[str, ...]
    specialist_source: str
    evidence: RecommendationEvidence
    finding_id: str
    platform_version: PlatformVersion = field(
        default_factory=lambda: PlatformVersion(
            platform_api_version=SPECIALIST_API_VERSION,
            engine_version=SPECIALIST_API_VERSION,
        )
    )
    provenance: PlatformProvenance = field(
        default_factory=lambda: PlatformProvenance(
            engine_name="specialist",
            engine_version=SPECIALIST_API_VERSION,
        )
    )
    lifecycle: PlatformLifecycle = field(
        default_factory=lambda: PlatformLifecycle(produced_at=datetime.now(UTC))
    )
    scope: PlatformScope = PlatformScope.REPOSITORY

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendation_id": self.recommendation_id,
            "title": self.title,
            "severity": self.severity,
            "priority": self.priority.value,
            "effort": self.effort.value,
            "confidence": self.confidence,
            "affected_components": list(self.affected_components),
            "specialist_source": self.specialist_source,
            "finding_id": self.finding_id,
            "evidence": self.evidence.to_dict(),
            "platform_version": self.platform_version.to_dict(),
            "provenance": {
                "engine_name": self.provenance.engine_name,
                "engine_version": self.provenance.engine_version,
            },
            "scope": self.scope.value,
        }


@dataclass(frozen=True)
class SpecialistAnalysisPayload:
    """Typed payload for PlatformResult from specialist pipeline."""

    recommendations: tuple[SpecialistRecommendation, ...]
    findings_analyzed: int
    specialists_invoked: tuple[str, ...]
    skipped_findings: int = 0

    @property
    def recommendation_count(self) -> int:
        return len(self.recommendations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "recommendations": [r.to_dict() for r in self.recommendations],
            "findings_analyzed": self.findings_analyzed,
            "specialists_invoked": list(self.specialists_invoked),
            "skipped_findings": self.skipped_findings,
            "recommendation_count": self.recommendation_count,
        }


def build_recommendation_id(
    specialist_id: str,
    finding_id: str,
    rule_id: str,
) -> str:
    return generate_id("rec", specialist_id, finding_id, rule_id)


def confidence_from_finding(confidence_level: str, base: float = 0.85) -> PlatformConfidence:
    boosts = {"high": 0.1, "medium": 0.0, "low": -0.15}
    score = min(1.0, max(0.1, base + boosts.get(confidence_level.lower(), 0.0)))
    return PlatformConfidence(
        score=score,
        source="specialist-deterministic",
        explanation=f"Derived from finding confidence ({confidence_level})",
    )
