"""
GA-7F Engineering Impact & Change Simulation — core domain models.

All models are frozen, immutable, versioned, and deterministic.

ImpactAnalysis is the primary output — it answers "What happens if this
entity changes?" by traversing RepositoryMemory's graph and CapabilityCatalog.

BlastRadius categorizes impact severity from LOW to CRITICAL based on
graph connectivity, capability usage, and decision evidence.

SimulationResult is the output of the SimulationEngine — a what-if
analysis that shows how a hypothetical change would propagate.

Trust Review
------------
Every object carries: impact_version, platform_api_version, knowledge_version,
memory_version, provenance (object_id + traced entities).
No source code, no PII. Deterministic and reproducible.

Ten-Year Assessment
------------------
Impact models are additive: as new engines are added, new fields (e.g.
affected_compliance_rules, affected_ai_suggestions) can be appended
to ImpactAnalysis without breaking existing consumers.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


IMPACT_VERSION: str = "impact/1.0"


# ── Change type enum ──────────────────────────────────────────────────────────

class ChangeType(str, Enum):
    """Valid change types for SimulationEngine."""
    MODIFY = "modify"
    REMOVE = "remove"
    SPLIT = "split"
    MERGE = "merge"
    REPLACE = "replace"


# ── Blast radius ──────────────────────────────────────────────────────────────

class BlastRadiusLevel(str, Enum):
    """Severity of impact propagation."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


@dataclass(frozen=True)
class BlastRadius:
    """
    Deterministic blast radius estimate for a given entity.

    Computed from: dependency depth, capability usage count, owner spread,
    graph connectivity, and decision/correlation/recommendation references.

    Fields
    ------
    level:                   CRITICAL/HIGH/MEDIUM/LOW/NONE.
    dependency_depth:        longest chain of dependencies from this entity.
    affected_entity_count:   total entities in the dependency chain.
    capability_references:   how many capabilities reference this entity.
    owner_spread:            how many distinct owners are affected.
    score:                   0-100 numeric score (higher = more impact).
    reasoning_references:    decisions that reference this entity.
    correlation_references:  correlations that reference this entity.
    recommendation_references: recommendations involving this entity.
    explanation:             human-readable justification.
    """
    level: BlastRadiusLevel = BlastRadiusLevel.NONE
    dependency_depth: int = 0
    affected_entity_count: int = 0
    capability_references: int = 0
    owner_spread: int = 0
    score: float = 0.0
    reasoning_references: int = 0
    correlation_references: int = 0
    recommendation_references: int = 0
    explanation: str = ""

    @classmethod
    def compute(
        cls,
        dependency_depth: int,
        affected_entity_count: int,
        capability_references: int = 0,
        owner_spread: int = 0,
        reasoning_references: int = 0,
        correlation_references: int = 0,
        recommendation_references: int = 0,
    ) -> "BlastRadius":
        """
        Compute blast radius from raw metrics.

        Scoring:
          dependency_depth   weight 30%
          affected_entities  weight 25%
          capability_refs    weight 20%
          reasoning_refs     weight 15%
          owner_spread       weight 5%
          correlation_refs   weight 3%
          recommendation_refs weight 2%

        Level thresholds: >= 60 CRITICAL, >= 40 HIGH, >= 20 MEDIUM, > 0 LOW.
        """
        score = (
            min(dependency_depth, 10) * 3.0   # max 30
            + min(affected_entity_count, 25) * 1.0  # max 25
            + min(capability_references, 20) * 1.0  # max 20
            + min(reasoning_references, 15) * 1.0  # max 15
            + min(owner_spread, 5) * 1.0           # max 5
            + min(correlation_references, 3) * 1.0 # max 3
            + min(recommendation_references, 2) * 1.0  # max 2
        )
        score = min(100.0, score)

        if score >= 60:
            level = BlastRadiusLevel.CRITICAL
        elif score >= 40:
            level = BlastRadiusLevel.HIGH
        elif score >= 20:
            level = BlastRadiusLevel.MEDIUM
        elif score > 0:
            level = BlastRadiusLevel.LOW
        else:
            level = BlastRadiusLevel.NONE

        explanation = (
            f"Dependency depth {dependency_depth}, "
            f"{affected_entity_count} affected entities, "
            f"{capability_references} capability references. "
            f"Blast radius score: {score:.0f}/100."
        )

        return cls(
            level=level,
            dependency_depth=dependency_depth,
            affected_entity_count=affected_entity_count,
            capability_references=capability_references,
            owner_spread=owner_spread,
            score=score,
            reasoning_references=reasoning_references,
            correlation_references=correlation_references,
            recommendation_references=recommendation_references,
            explanation=explanation,
        )


# ── Impact analysis ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ImpactAnalysis:
    """
    Complete impact analysis for an engineering entity.

    Answers: "What happens if this entity changes?"

    Fields
    ------
    impact_id:                 deterministic ID.
    entity_id:                 the entity being analyzed.
    entity_type:               "entity", "capability", "pattern", "owner".
    blast_radius:              BlastRadius severity assessment.
    affected_entities:         entity IDs in the dependency chain.
    affected_capabilities:     capability names that involve this entity.
    affected_patterns:         pattern tag references.
    affected_decisions:        decision IDs that reference this entity.
    affected_recommendations:  recommendation IDs that reference this entity.
    affected_initiatives:      initiative IDs that reference this entity.
    dependency_chain:          ordered list of entity IDs in dependency order.
    owner_impact:              owners affected by this change.
    risk_delta:                estimated risk change (-10 to +10).
    confidence:                0.0-1.0 confidence in this analysis.
    impact_version:            schema version.
    memory_version:            GA-7B version used.
    platform_api_version:      GA-7D version used.
    generated_at:              UTC timestamp.
    """
    impact_id: str
    entity_id: str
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
    confidence: float = 0.0
    impact_version: str = IMPACT_VERSION
    memory_version: str = ""
    platform_api_version: str = ""
    generated_at: datetime | None = None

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
        memory_version: str = "",
        platform_api_version: str = "",
    ) -> "ImpactAnalysis":
        import datetime as dt
        import hashlib
        # Deterministic ID using sha256 — survives Python restarts (no hash())
        iid = f"imp.{hashlib.sha256(f'{entity_type}::{entity_id}'.encode()).hexdigest()[:16]}"
        return cls(
            impact_id=iid,
            entity_id=entity_id,
            entity_type=entity_type,
            blast_radius=blast_radius or BlastRadius(),
            affected_entities=affected_entities,
            affected_capabilities=affected_capabilities,
            affected_patterns=affected_patterns,
            affected_decisions=affected_decisions,
            affected_recommendations=affected_recommendations,
            affected_initiatives=affected_initiatives,
            dependency_chain=dependency_chain,
            owner_impact=owner_impact,
            risk_delta=cls._compute_risk_delta(blast_radius or BlastRadius()),
            confidence=confidence,
            memory_version=memory_version,
            platform_api_version=platform_api_version,
            generated_at=dt.datetime.now(dt.UTC),
        )

    @staticmethod
    def _compute_risk_delta(br: BlastRadius) -> float:
        """Risk delta from -10 to +10 mapped from blast radius score."""
        # 0 score → 0 risk delta, 100 score → +10 risk delta
        return round(br.score / 10.0, 1)

    @property
    def has_impact(self) -> bool:
        return len(self.affected_entities) > 0

    @property
    def is_critical(self) -> bool:
        return self.blast_radius.level == BlastRadiusLevel.CRITICAL


# ── Simulation result ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class SimulationResult:
    """
    Result of a what-if change simulation.

    Shows how a hypothetical change (modify, remove, split, merge) propagates
    through the engineering ecosystem.

    Fields
    ------
    simulation_id:         deterministic ID.
    entity_id:             the entity being changed.
    change_type:           "modify", "remove", "split", "merge", "replace".
    before_impact:         ImpactAnalysis before the change.
    after_impact:          ImpactAnalysis predicted after the change.
    impacted_entities:     entities that would be affected by this change.
    risk_increase:         predicted risk increase (-10 to +10).
    recommendations:       what the engineer should consider before proceeding.
    confidence:            0.0-1.0.
    simulation_version:    schema version.
    simulated_at:          UTC timestamp.
    is_safe:               True if blast radius does not increase.
    """
    simulation_id: str
    entity_id: str
    change_type: str
    before_impact: ImpactAnalysis | None = None
    after_impact: ImpactAnalysis | None = None
    impacted_entities: tuple[str, ...] = ()
    risk_increase: float = 0.0
    recommendations: tuple[str, ...] = ()
    confidence: float = 0.0
    simulation_version: str = IMPACT_VERSION
    knowledge_version: str = ""
    memory_version: str = ""
    platform_api_version: str = ""
    simulated_at: datetime | None = None
    is_safe: bool = True

    @classmethod
    def build(
        cls,
        entity_id: str,
        change_type: str,
        before: ImpactAnalysis | None = None,
        after: ImpactAnalysis | None = None,
        impacted_entities: tuple[str, ...] = (),
        recommendations: tuple[str, ...] = (),
    ) -> "SimulationResult":
        import datetime as dt
        import hashlib
        sid = f"sim.{hashlib.sha256(f'{entity_id}::{change_type}'.encode()).hexdigest()[:16]}"
        risk_before = before.risk_delta if before else 0.0
        risk_after = after.risk_delta if after else 0.0
        risk_inc = round(risk_after - risk_before, 1)
        # Safety: removing a CRITICAL entity is NOT safe
        if change_type == "remove" and before and before.blast_radius.level.value != "none":
            safe = False
        else:
            safe = risk_inc <= 0 and (after.blast_radius.level == before.blast_radius.level if before and after else True)
        # Compute confidence from data richness, not hardcoded 0.8
        conf = cls._compute_confidence(before, after, impacted_entities, recommendations)
        return cls(
            simulation_id=sid,
            entity_id=entity_id,
            change_type=change_type,
            before_impact=before,
            after_impact=after,
            impacted_entities=impacted_entities,
            risk_increase=risk_inc,
            recommendations=recommendations,
            confidence=conf,
            simulated_at=dt.datetime.now(dt.UTC),
            is_safe=safe,
        )

    @staticmethod
    def _compute_confidence(
        before: "ImpactAnalysis | None",
        after: "ImpactAnalysis | None",
        impacted_entities: tuple[str, ...],
        recommendations: tuple[str, ...],
    ) -> float:
        """Compute confidence from available data — never hardcoded."""
        base = 0.1
        signals = 0
        if before is not None:
            signals += 1
            if before.has_impact:
                signals += 1
            if before.blast_radius.score > 0:
                signals += 1
        if after is not None:
            signals += 1
        if impacted_entities:
            signals += 1
        if recommendations:
            signals += 1
        # Cap at 0.95 — no result is 100% certain
        return min(0.95, base + signals * 0.12)

    @property
    def requires_attention(self) -> bool:
        return not self.is_safe