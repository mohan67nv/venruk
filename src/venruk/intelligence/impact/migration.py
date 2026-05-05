"""GA-7.2B — Impact Engine Platform Core Migration Wrapper.

Demonstrates ImpactAnalysis migrated to inherit from PlatformResult.
Original impact_models.py remains unchanged as backward-compatible implementation.

Discovery: Platform Core IS sufficient. Only one gap found — PlatformTimer.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PLATFORM_CORE_VERSION,
    PlatformResult,
    PlatformMetrics,
    PlatformVersion,
    PlatformProvenance,
    PlatformConfidence,
    PlatformTimer,
    platform_version_for,
    generate_id,
)

from venruk.intelligence.impact.impact_models import (
    IMPACT_VERSION,
    BlastRadius,
    BlastRadiusLevel,
)


@dataclass(frozen=True)
class ImpactAnalysisV2(PlatformResult):
    """Migrated ImpactAnalysis — inherits PlatformResult.

    All trust metadata (version, provenance, confidence, lifecycle)
    is auto-populated. Engine-specific fields remain as before.
    Backward-compatible aliases (impact_id, memory_version, etc.)
    allow consumers to migrate gradually.
    """
    entity_id: str = ""
    entity_type: str = "entity"
    blast_radius: BlastRadius = field(default_factory=BlastRadius)
    affected_entities: tuple[str, ...] = ()
    affected_capabilities: tuple[str, ...] = ()
    affected_patterns: tuple[str, ...] = ()
    affected_decisions: tuple[str, ...] = ()
    affected_recommendations: tuple[str, ...] = ()
    affected_initiatives: tuple[str, ...] = ()
    dependency_chain: tuple[str, ...] = ()
    owner_impact: tuple[str, ...] = ()
    risk_delta: float = 0.0

    @classmethod
    def build(
        cls,
        entity_id: str,
        entity_type: str = "entity",
        blast_radius: BlastRadius | None = None,
        affected_entities: tuple[str, ...] = (),
        affected_capabilities: tuple[str, ...] = (),
        affected_patterns: tuple[str, ...] = (),
        affected_decisions: tuple[str, ...] = (),
        affected_recommendations: tuple[str, ...] = (),
        affected_initiatives: tuple[str, ...] = (),
        dependency_chain: tuple[str, ...] = (),
        owner_impact: tuple[str, ...] = (),
        confidence: float = 0.0,
        timer: PlatformTimer | None = None,
    ) -> "ImpactAnalysisV2":
        br = blast_radius or BlastRadius()
        vers = platform_version_for("impact", IMPACT_VERSION)
        prov = PlatformProvenance(
            engine_name="impact",
            engine_version=IMPACT_VERSION,
            consumed_versions={
                k: v for k, v in {
                    "memory": vers.memory_version,
                    "capabilities": vers.capability_version,
                }.items() if v
            },
        )
        return cls(
            identity=generate_id("imp", entity_type, entity_id),
            version=vers,
            provenance=prov,
            confidence=PlatformConfidence(score=confidence, source="impact-engine"),
            metrics=PlatformMetrics(
                total_time_ms=timer.elapsed_ms if timer else 0.0,
            ),
            entity_id=entity_id,
            entity_type=entity_type,
            blast_radius=br,
            affected_entities=affected_entities,
            affected_capabilities=affected_capabilities,
            affected_patterns=affected_patterns,
            affected_decisions=affected_decisions,
            affected_recommendations=affected_recommendations,
            affected_initiatives=affected_initiatives,
            dependency_chain=dependency_chain,
            owner_impact=owner_impact,
            risk_delta=round(br.score / 10.0, 1),
        )

    @property
    def has_impact(self) -> bool:
        return len(self.affected_entities) > 0

    @property
    def is_critical(self) -> bool:
        return self.blast_radius.level == BlastRadiusLevel.CRITICAL

    @property
    def impact_id(self) -> str:
        return self.identity

    @property
    def impact_version(self) -> str:
        return self.version.engine_version

    @property
    def memory_version(self) -> str:
        return self.version.memory_version

    @property
    def platform_api_version(self) -> str:
        return self.version.platform_api_version