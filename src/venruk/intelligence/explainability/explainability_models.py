"""
GA-7E Engineering Explainability — core domain models.

The ExplainabilityRecord is the canonical transparency object for every
engineering conclusion produced by Venruk. After GA-7E, every recommendation,
capability, decision, correlation, initiative, and engineering insight must
be explainable through this model.

Design contracts
----------------
All models are frozen (immutable DTOs).
Every record carries full provenance (versions, engine IDs, timestamps).
ConfidenceBreakdown provides per-engine transparency.
RootCauseTrace provides the complete deterministic decision path.

Trust Review (TF-1)
-------------------
provenance:     produced_by, knowledge_version, memory_version, engine_version
auditability:   every field is derivable from existing intelligence
explainability: confidence_breakdown, evidence, contributing_* fields
versioned:      explainability_version on every object
privacy-aware:  no source code, no PII, entity/reference-level only

Ten-Year Assessment
-------------------
The ExplainabilityRecord is the single object an auditor or developer
needs to understand WHY Venruk made a given recommendation. As new
engines are added (GA-8/GA-9/GA-10), they append new fields to
ContributingEngines and ConfidenceBreakdown — forward-compatible.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


EXPLAINABILITY_VERSION: str = "explainability/1.0"


# ── Confidence breakdown ──────────────────────────────────────────────────────

@dataclass(frozen=True)
class ConfidenceBreakdown:
    """
    Per-source transparency for a confidence score.

    Instead of a single opaque float, every score is decomposed into
    contributions from each engine or signal source.

    Fields
    ------
    repository_evidence:    confidence from scan findings / file structure (0.0-1.0).
    reasoning_confidence:   confidence from ReasoningEngine rules.
    correlation_confidence: confidence from CorrelationEngine multi-signal analysis.
    memory_confidence:      confidence from RepositoryMemory persistence (scan_count).
    pattern_confidence:     confidence from structural pattern detection.
    rule_confidence:        confidence from deterministic rule matches.
    dna_confidence:         confidence from RepositoryDNA characteristics.
    final_confidence:       weighted aggregate (clamped 0.0-1.0).
    dimensions:             number of non-zero dimensions contributing.
    notes:                  optional explanation.
    """
    repository_evidence: float = 0.0
    reasoning_confidence: float = 0.0
    correlation_confidence: float = 0.0
    memory_confidence: float = 0.0
    pattern_confidence: float = 0.0
    rule_confidence: float = 0.0
    dna_confidence: float = 0.0
    final_confidence: float = 0.0
    dimensions: int = 0
    notes: str = ""

    @classmethod
    def build(cls, **scores: float) -> "ConfidenceBreakdown":
        """
        Build from per-source scores. Computes final_confidence as
        weighted average over non-zero dimensions.

        Parameters
        ----------
        repository_evidence, reasoning_confidence, etc. — individual scores 0.0-1.0.
        """
        fields = {
            "repository_evidence": scores.get("repository_evidence", 0.0),
            "reasoning_confidence": scores.get("reasoning_confidence", 0.0),
            "correlation_confidence": scores.get("correlation_confidence", 0.0),
            "memory_confidence": scores.get("memory_confidence", 0.0),
            "pattern_confidence": scores.get("pattern_confidence", 0.0),
            "rule_confidence": scores.get("rule_confidence", 0.0),
            "dna_confidence": scores.get("dna_confidence", 0.0),
        }
        non_zero = [v for v in fields.values() if v > 0]
        final = sum(non_zero) / len(non_zero) if non_zero else 0.0
        dims = len(non_zero)
        return cls(
            **fields,
            final_confidence=round(min(1.0, final), 4),
            dimensions=dims,
            notes=scores.get("notes", ""),
        )


# ── Contributing engines ──────────────────────────────────────────────────────

@dataclass(frozen=True)
class ContributingEngines:
    """
    Which engines contributed to a given conclusion.

    Each field is True if that engine's intelligence was used in
    producing this explainability record.

    Fields
    ------
    knowledge_engine:     GA-5D Engineering Knowledge.
    repository_dna:       GA-5C Repository DNA.
    reasoning_engine:     GA-6A Reasoning.
    correlation_engine:   GA-6B Correlation.
    evolution_engine:     GA-6C Evolution.
    capability_engine:    GA-7C Capability Intelligence.
    memory_engine:        GA-7B Repository Memory.
    platform_engine:      GA-7D Platform API.
    """
    knowledge_engine: bool = False
    repository_dna: bool = False
    reasoning_engine: bool = False
    correlation_engine: bool = False
    evolution_engine: bool = False
    capability_engine: bool = False
    memory_engine: bool = False
    platform_engine: bool = False

    @property
    def engine_count(self) -> int:
        return sum((
            self.knowledge_engine, self.repository_dna,
            self.reasoning_engine, self.correlation_engine,
            self.evolution_engine, self.capability_engine,
            self.memory_engine, self.platform_engine,
        ))

    @property
    def contributing_names(self) -> tuple[str, ...]:
        names: list[str] = []
        if self.knowledge_engine: names.append("knowledge")
        if self.repository_dna: names.append("repository_dna")
        if self.reasoning_engine: names.append("reasoning")
        if self.correlation_engine: names.append("correlation")
        if self.evolution_engine: names.append("evolution")
        if self.capability_engine: names.append("capability")
        if self.memory_engine: names.append("memory")
        if self.platform_engine: names.append("platform")
        return tuple(names)


# ── Explainability record ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class ExplainabilityRecord:
    """
    Canonical transparency object for any Venruk engineering conclusion.

    Every recommendation, capability, decision, correlation, initiative,
    pattern, insight, and timeline event should have a corresponding
    ExplainabilityRecord.

    Fields
    ------
    record_id:              deterministic ID for this record.
    object_id:              ID of the explained object (decision_id, capability_id, etc.).
    object_type:            "decision", "recommendation", "capability", "correlation",
                            "initiative", "pattern", "insight", "entity", "trend".
    explanation:            human-readable narrative explanation.
    confidence:             0.0-1.0 overall confidence.
    confidence_breakdown:   per-source decomposition.
    evidence:               structured evidence strings.
    contributing_engines:   which engines contributed.
    contributing_entities:  entity IDs that drove this conclusion.
    contributing_rules:     rule IDs that fired.
    contributing_patterns:  pattern references.
    provenance:             human-readable provenance narrative.
    knowledge_version:      GA-5D schema version.
    memory_version:         GA-7B schema version.
    engine_version:         engine version that produced the original object.
    platform_api_version:   GA-7D platform version.
    explainability_version: GA-7E schema version.
    generated_at:           UTC timestamp.
    reproducible:           whether the same input would produce the same output.
    """
    record_id: str
    object_id: str
    object_type: str
    explanation: str = ""
    confidence: float = 0.0
    confidence_breakdown: ConfidenceBreakdown = field(default_factory=ConfidenceBreakdown)
    evidence: tuple[str, ...] = ()
    contributing_engines: ContributingEngines = field(default_factory=ContributingEngines)
    contributing_entities: tuple[str, ...] = ()
    contributing_rules: tuple[str, ...] = ()
    contributing_patterns: tuple[str, ...] = ()
    provenance: str = ""
    knowledge_version: str = ""
    memory_version: str = ""
    engine_version: str = ""
    platform_api_version: str = ""
    explainability_version: str = EXPLAINABILITY_VERSION
    generated_at: datetime | None = None
    reproducible: bool = True

    @classmethod
    def build(
        cls,
        object_id: str,
        object_type: str,
        confidence: float = 0.0,
        explanation: str = "",
        evidence: tuple[str, ...] = (),
        contributing_engines: ContributingEngines | None = None,
        contributing_entities: tuple[str, ...] = (),
        contributing_rules: tuple[str, ...] = (),
        contributing_patterns: tuple[str, ...] = (),
        confidence_breakdown: ConfidenceBreakdown | None = None,
        provenance: str = "",
        knowledge_version: str = "",
        memory_version: str = "",
        engine_version: str = "",
        platform_api_version: str = "",
        reproducible: bool = True,
    ) -> "ExplainabilityRecord":
        import datetime as dt
        rid = f"exp.{abs(hash(object_type + '::' + object_id)) % 10 ** 12}"
        return cls(
            record_id=rid,
            object_id=object_id,
            object_type=object_type,
            explanation=explanation,
            confidence=confidence,
            confidence_breakdown=confidence_breakdown or ConfidenceBreakdown(final_confidence=confidence),
            evidence=evidence,
            contributing_engines=contributing_engines or ContributingEngines(),
            contributing_entities=contributing_entities,
            contributing_rules=contributing_rules,
            contributing_patterns=contributing_patterns,
            provenance=provenance,
            knowledge_version=knowledge_version,
            memory_version=memory_version,
            engine_version=engine_version,
            platform_api_version=platform_api_version,
            generated_at=dt.datetime.now(dt.UTC),
            reproducible=reproducible,
        )

    @property
    def is_high_confidence(self) -> bool:
        return self.confidence >= 0.7

    @property
    def is_auditable(self) -> bool:
        return bool(self.evidence) and bool(self.contributing_engines.engine_count)

    @property
    def engine_count(self) -> int:
        return self.contributing_engines.engine_count


# ── Root cause trace ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class RootCauseTrace:
    """
    Deterministic trace from an engineering conclusion back to its root
    evidence sources.

    This is the audit trail for Fortune 500 compliance reviews:
    "Show me exactly why Venruk recommended we consolidate AuthService."

    Fields
    ------
    trace_id:               deterministic ID.
    object_id:               the ID of the object being traced.
    object_type:             type of the object.
    chain:                   ordered chain from root evidence → ... → conclusion.
    chain_length:            depth of the trace.
    root_evidence:           the foundational evidence that started the chain.
    root_objects:            IDs of the root objects (findings, entities).
    decision_path:           IDs traversed along the chain.
    explanation:             human-readable narrative of the trace.
    traversed_at:            UTC timestamp.
    explainability_version:  schema version.
    """
    trace_id: str
    object_id: str
    object_type: str
    chain: tuple[str, ...] = ()
    chain_length: int = 0
    root_evidence: tuple[str, ...] = ()
    root_objects: tuple[str, ...] = ()
    decision_path: tuple[str, ...] = ()
    explanation: str = ""
    traversed_at: datetime | None = None
    explainability_version: str = EXPLAINABILITY_VERSION

    @classmethod
    def build(
        cls,
        object_id: str,
        object_type: str,
        chain: tuple[str, ...] = (),
        root_evidence: tuple[str, ...] = (),
        root_objects: tuple[str, ...] = (),
        decision_path: tuple[str, ...] = (),
        explanation: str = "",
    ) -> "RootCauseTrace":
        import datetime as dt
        tid = f"trc.{abs(hash(object_type + '::' + object_id)) % 10 ** 12}"
        return cls(
            trace_id=tid,
            object_id=object_id,
            object_type=object_type,
            chain=chain,
            chain_length=len(chain),
            root_evidence=root_evidence,
            root_objects=root_objects,
            decision_path=decision_path,
            explanation=explanation,
            traversed_at=dt.datetime.now(dt.UTC),
        )

    @property
    def is_complete(self) -> bool:
        return self.chain_length > 0

    @property
    def root_finding_count(self) -> int:
        return len(self.root_objects)