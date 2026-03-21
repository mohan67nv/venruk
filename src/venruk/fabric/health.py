"""GA-8D — Organization Health Engine.

Computes deterministic health scores from federated knowledge and reasoning.
All scores are explainable — every number references a specific source.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformResult, PlatformScope, PlatformConfidence,
    PlatformProvenance, platform_version_for, generate_id,
)

HEALTH_VERSION = "org-health/1.0"


@dataclass(frozen=True)
class HealthDimension(PlatformResult):
    """A single scored health dimension for the organization."""
    dimension: str = ""
    score: float = 0.0          # 0.0–10.0
    label: str = ""             # "excellent" | "good" | "fair" | "poor" | "unknown"
    description: str = ""
    evidence_count: int = 0

    @classmethod
    def build(cls, dimension: str, score: float, evidence_count: int = 0) -> "HealthDimension":
        score = max(0.0, min(10.0, score))
        if score >= 8.0:   label = "excellent"
        elif score >= 6.0: label = "good"
        elif score >= 4.0: label = "fair"
        elif score > 0.0:  label = "poor"
        else:               label = "unknown"
        return cls(
            identity=generate_id("hdim", dimension, scope=PlatformScope.ORGANIZATION),
            dimension=dimension, score=round(score, 2),
            label=label, evidence_count=evidence_count,
            version=platform_version_for("fabric", HEALTH_VERSION),
        )

    @property
    def is_healthy(self) -> bool:
        return self.score >= 6.0


@dataclass(frozen=True)
class OrganizationHealth(PlatformResult):
    """Complete health report for an organization."""
    organization_id: str = ""
    overall_score: float = 0.0
    overall_label: str = "unknown"
    dimensions: tuple[HealthDimension, ...] = ()
    total_repos: int = 0
    active_repos: int = 0
    total_entities: int = 0
    shared_entities: int = 0
    total_decisions: int = 0
    high_priority_decisions: int = 0
    total_recommendations: int = 0

    @classmethod
    def build(
        cls,
        organization_id: str,
        dimensions: tuple[HealthDimension, ...],
        registry_stats: dict,
        federation_result: Any,
        reasoning_result: Any,
    ) -> "OrganizationHealth":
        overall = (sum(d.score for d in dimensions) / len(dimensions)) if dimensions else 0.0
        if overall >= 8.0:   label = "excellent"
        elif overall >= 6.0: label = "good"
        elif overall >= 4.0: label = "fair"
        elif overall > 0.0:  label = "poor"
        else:                 label = "unknown"
        vers = platform_version_for("fabric", HEALTH_VERSION)
        prov = PlatformProvenance(engine_name="org-health", engine_version=HEALTH_VERSION)
        return cls(
            identity=generate_id("ohealth", organization_id, scope=PlatformScope.ORGANIZATION),
            version=vers, provenance=prov,
            confidence=PlatformConfidence(score=overall/10.0, source="org-health"),
            organization_id=organization_id,
            overall_score=round(overall, 2),
            overall_label=label,
            dimensions=dimensions,
            total_repos=registry_stats.get("total_repos", 0),
            active_repos=registry_stats.get("active", 0),
            total_entities=getattr(federation_result, "entities_found", 0),
            shared_entities=len(getattr(federation_result, "shared_entities", ())),
            total_decisions=len(getattr(reasoning_result, "decisions", ())),
            high_priority_decisions=len(getattr(reasoning_result, "high_priority_decisions", ())),
            total_recommendations=len(getattr(reasoning_result, "recommendations", ())),
        )


class OrganizationHealthEngine:
    """Deterministic health scoring from existing intelligence."""

    def compute(
        self,
        registry_stats: dict,
        federation_result: Any,
        reasoning_result: Any,
        organization_id: str = "",
    ) -> OrganizationHealth:
        dims = []

        # Dimension 1: Active repository coverage
        total = registry_stats.get("total_repos", 0)
        active = registry_stats.get("active", 0)
        coverage = (active / total) if total > 0 else 0.0
        dims.append(HealthDimension.build("repository_coverage", coverage * 10, total))

        # Dimension 2: Knowledge sharing (shared entities ratio)
        entities = getattr(federation_result, "entities_found", 0)
        shared = len(getattr(federation_result, "shared_entities", ()))
        sharing = (shared / entities) if entities > 0 else 0.0
        dims.append(HealthDimension.build("knowledge_sharing", sharing * 10, entities))

        # Dimension 3: Decision health (fewer high-priority = healthier)
        decisions = getattr(reasoning_result, "decisions", ())
        high_pri = getattr(reasoning_result, "high_priority_decisions", ())
        decision_score = max(0.0, 10.0 - len(high_pri) * 1.5)
        dims.append(HealthDimension.build("engineering_decisions", decision_score, len(decisions)))

        # Dimension 4: Conflicts (fewer = healthier)
        conflicts = getattr(federation_result, "conflicts_found", 0)
        conflict_score = max(0.0, 10.0 - conflicts * 2.0)
        dims.append(HealthDimension.build("knowledge_consistency", conflict_score, conflicts))

        return OrganizationHealth.build(
            organization_id, tuple(dims),
            registry_stats, federation_result, reasoning_result,
        )