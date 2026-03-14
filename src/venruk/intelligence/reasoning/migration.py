"""GA-7.2C — Reasoning Engine Platform Core Migration Wrapper.

Migrates EngineeringDecision, EngineeringInsight, EngineeringAction,
and DecisionEvidence to inherit from Platform Core contracts.

Key changes:
  - abs(hash(...)) → generate_id() (deterministic SHA-256)
  - reasoning_version → PlatformVersion
  - produced_at → PlatformLifecycle
  - DecisionConfidence → PlatformConfidence (normalized float)
  - Manual timing → PlatformTimer
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from venruk.platform import (
    PlatformResult,
    PlatformMetrics,
    PlatformVersion,
    PlatformProvenance,
    PlatformConfidence,
    PlatformTimer,
    platform_version_for,
    generate_id,
)

from venruk.intelligence.reasoning.models import (
    REASONING_VERSION,
    DecisionType,
    DecisionPriority,
)


@dataclass(frozen=True)
class DecisionEvidenceV2(PlatformResult):
    """Migrated DecisionEvidence — inherits PlatformResult for trust metadata."""
    evidence_id: str = ""
    evidence_type: str = ""
    referenced_id: str = ""
    value: str = ""
    description: str = ""

    @classmethod
    def build(
        cls,
        evidence_type: str,
        referenced_id: str,
        value: str,
        confidence: float = 1.0,
        description: str = "",
    ) -> "DecisionEvidenceV2":
        vers = platform_version_for("reasoning", REASONING_VERSION)
        return cls(
            identity=generate_id("dev", evidence_type, referenced_id, value),
            evidence_id=generate_id("dev", evidence_type, referenced_id, value),
            evidence_type=evidence_type,
            referenced_id=referenced_id,
            value=value,
            confidence=PlatformConfidence(score=confidence, source="reasoning-evidence"),
            description=description,
            version=vers,
            provenance=PlatformProvenance(
                engine_name="reasoning",
                engine_version=REASONING_VERSION,
            ),
        )


@dataclass(frozen=True)
class EngineeringDecisionV2(PlatformResult):
    """Migrated EngineeringDecision — inherits PlatformResult.

    All trust metadata auto-populated. IDs use SHA-256.
    """
    decision_type: str = ""
    title: str = ""
    description: str = ""
    priority: str = "medium"
    evidence: tuple[Any, ...] = ()
    affected_entity_ids: tuple[str, ...] = ()
    actions: tuple[Any, ...] = ()
    rule_id: str = ""
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        decision_type: DecisionType,
        title: str,
        description: str,
        priority: DecisionPriority,
        evidence: tuple[Any, ...] = (),
        affected_entity_ids: tuple[str, ...] = (),
        actions: tuple[Any, ...] = (),
        rule_id: str = "",
        confidence: float = 1.0,
        timer: PlatformTimer | None = None,
    ) -> "EngineeringDecisionV2":
        vers = platform_version_for("reasoning", REASONING_VERSION)
        return cls(
            identity=generate_id("dec", rule_id, decision_type.value, title),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="reasoning",
                engine_version=REASONING_VERSION,
            ),
            confidence=PlatformConfidence(score=confidence, source="reasoning-decision"),
            metrics=PlatformMetrics(
                total_time_ms=timer.elapsed_ms if timer else 0.0,
            ),
            decision_type=decision_type.value,
            title=title,
            description=description,
            priority=priority.value,
            evidence=evidence,
            affected_entity_ids=affected_entity_ids,
            actions=actions,
            rule_id=rule_id,
        )

    @property
    def decision_id(self) -> str:
        return self.identity

    @property
    def reasoning_version(self) -> str:
        return self.version.engine_version


@dataclass(frozen=True)
class EngineeringInsightV2(PlatformResult):
    """Migrated EngineeringInsight."""
    insight_type: str = ""
    title: str = ""
    description: str = ""
    decision_ids: tuple[str, ...] = ()
    priority: str = "info"
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        insight_type: str,
        title: str,
        description: str,
        priority: DecisionPriority | None = None,
        decision_ids: tuple[str, ...] = (),
        confidence: float = 1.0,
    ) -> "EngineeringInsightV2":
        vers = platform_version_for("reasoning", REASONING_VERSION)
        return cls(
            identity=generate_id("ins", insight_type, title),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="reasoning",
                engine_version=REASONING_VERSION,
            ),
            confidence=PlatformConfidence(score=confidence, source="reasoning-insight"),
            insight_type=insight_type,
            title=title,
            description=description,
            decision_ids=decision_ids,
            priority=priority.value if priority else "info",
        )

    @property
    def insight_id(self) -> str:
        return self.identity

    @property
    def reasoning_version(self) -> str:
        return self.version.engine_version