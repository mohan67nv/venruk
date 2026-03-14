"""GA-7.2D — Correlation & Evolution Engines Platform Core Migration.

Completes Platform Core adoption for the remaining core intelligence engines.
Key changes: abs(hash(...)) → generate_id(), version constants → PlatformVersion,
produced_at → PlatformLifecycle, confidence → PlatformConfidence.
"""
from __future__ import annotations

from dataclasses import dataclass, field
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

from venruk.intelligence.correlation.models import (
    CORRELATION_VERSION,
    CorrelationType,
)


# ══════════════════════════════════════════════════════════════════════════════
# Correlation Engine
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class CorrelationV2(PlatformResult):
    """Migrated Correlation — inherits PlatformResult."""
    correlation_type: str = ""
    title: str = ""
    description: str = ""
    signals: tuple[Any, ...] = ()
    affected_entity_ids: tuple[str, ...] = ()
    decision_ids: tuple[str, ...] = ()
    strategy_id: str = ""
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        correlation_type: CorrelationType,
        title: str,
        description: str,
        confidence: float = 1.0,
        strategy_id: str = "",
        signals: tuple[Any, ...] = (),
        affected_entity_ids: tuple[str, ...] = (),
        decision_ids: tuple[str, ...] = (),
    ) -> "CorrelationV2":
        vers = platform_version_for("correlation", CORRELATION_VERSION)
        return cls(
            identity=generate_id("cor", strategy_id, correlation_type.value, title),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="correlation",
                engine_version=CORRELATION_VERSION,
                consumed_versions={
                    "reasoning": vers.reasoning_version,
                },
            ),
            confidence=PlatformConfidence(score=confidence, source="correlation-engine"),
            correlation_type=correlation_type.value,
            title=title,
            description=description,
            signals=signals,
            affected_entity_ids=affected_entity_ids,
            decision_ids=decision_ids,
            strategy_id=strategy_id,
        )

    @property
    def correlation_id(self) -> str:
        return self.identity

    @property
    def correlation_version(self) -> str:
        return self.version.engine_version


@dataclass(frozen=True)
class RootCauseV2(PlatformResult):
    """Migrated RootCause — inherits PlatformResult."""
    title: str = ""
    description: str = ""
    correlation_ids: tuple[str, ...] = ()
    evidence: tuple[Any, ...] = ()
    severity: str = "medium"
    affected_entity_ids: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        title: str,
        description: str,
        severity: str = "medium",
        correlation_ids: tuple[str, ...] = (),
        evidence: tuple[Any, ...] = (),
        affected_entity_ids: tuple[str, ...] = (),
        confidence: float = 1.0,
    ) -> "RootCauseV2":
        vers = platform_version_for("correlation", CORRELATION_VERSION)
        return cls(
            identity=generate_id("rc", title, severity),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="correlation",
                engine_version=CORRELATION_VERSION,
            ),
            confidence=PlatformConfidence(score=confidence, source="correlation-root-cause"),
            title=title,
            description=description,
            severity=severity,
            correlation_ids=correlation_ids,
            evidence=evidence,
            affected_entity_ids=affected_entity_ids,
        )

    @property
    def root_cause_id(self) -> str:
        return self.identity

    @property
    def correlation_version(self) -> str:
        return self.version.engine_version


@dataclass(frozen=True)
class EngineeringInitiativeV2(PlatformResult):
    """Migrated EngineeringInitiative — inherits PlatformResult."""
    title: str = ""
    description: str = ""
    priority: str = "medium"
    root_cause_ids: tuple[str, ...] = ()
    cluster_ids: tuple[str, ...] = ()
    decision_ids: tuple[str, ...] = ()
    affected_entity_ids: tuple[str, ...] = ()
    impacts: tuple[Any, ...] = ()
    effort: str = "months"
    evidence: tuple[Any, ...] = ()
    tags: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        title: str,
        description: str,
        priority: str,
        root_cause_ids: tuple[str, ...] = (),
        decision_ids: tuple[str, ...] = (),
        affected_entity_ids: tuple[str, ...] = (),
        confidence: float = 1.0,
        effort: str = "months",
    ) -> "EngineeringInitiativeV2":
        vers = platform_version_for("correlation", CORRELATION_VERSION)
        return cls(
            identity=generate_id("ini", priority, title),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="correlation",
                engine_version=CORRELATION_VERSION,
            ),
            confidence=PlatformConfidence(score=confidence, source="correlation-initiative"),
            title=title,
            description=description,
            priority=priority,
            root_cause_ids=root_cause_ids,
            decision_ids=decision_ids,
            affected_entity_ids=affected_entity_ids,
            effort=effort,
        )

    @property
    def initiative_id(self) -> str:
        return self.identity

    @property
    def correlation_version(self) -> str:
        return self.version.engine_version


# ══════════════════════════════════════════════════════════════════════════════
# Evolution Engine
# ══════════════════════════════════════════════════════════════════════════════

from venruk.intelligence.evolution.models import EVOLUTION_VERSION


@dataclass(frozen=True)
class EvolutionSnapshotV2(PlatformResult):
    """Migrated EvolutionSnapshot — inherits PlatformResult."""
    health_score: float = 0.0
    testing_maturity: float = 0.0
    security_maturity: float = 0.0
    documentation_maturity: float = 0.0
    owner_concentration: float = 0.0
    decision_count: int = 0
    high_priority_decision_count: int = 0
    correlation_count: int = 0
    initiative_count: int = 0
    root_cause_count: int = 0
    critical_root_cause_count: int = 0
    decision_types: tuple[str, ...] = ()
    correlation_types: tuple[str, ...] = ()
    initiative_titles: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def build(
        cls,
        scan_id: str,
        captured_at: Any = None,
        health_score: float = 0.0,
    ) -> "EvolutionSnapshotV2":
        import datetime
        ts = captured_at if captured_at is not None else datetime.datetime.now(datetime.UTC)
        vers = platform_version_for("evolution", EVOLUTION_VERSION)
        return cls(
            identity=generate_id("esnap", scan_id, str(ts.isoformat())),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="evolution",
                engine_version=EVOLUTION_VERSION,
                consumed_versions={
                    "knowledge": vers.knowledge_version,
                    "reasoning": vers.reasoning_version,
                    "correlation": vers.correlation_version,
                },
            ),
            scan_id=scan_id,
            health_score=health_score,
        )

    @property
    def snapshot_id(self) -> str:
        return self.identity

    @property
    def evolution_version(self) -> str:
        return self.version.engine_version

    @property
    def knowledge_version(self) -> str:
        return self.version.knowledge_version

    @property
    def reasoning_version(self) -> str:
        return self.version.reasoning_version

    @property
    def correlation_version(self) -> str:
        return self.version.correlation_version


@dataclass(frozen=True)
class EvolutionMetricsV2(PlatformMetrics):
    """Migrated EvolutionMetrics — inherits PlatformMetrics."""
    snapshots_analyzed: int = 0
    deltas_computed: int = 0
    trends_detected: int = 0
    improving_dimensions: int = 0
    degrading_dimensions: int = 0
    stable_dimensions: int = 0
    unstable_dimensions: int = 0
    insufficient_data_dimensions: int = 0
    recurring_issues_detected: int = 0
    period_days: float = 0.0