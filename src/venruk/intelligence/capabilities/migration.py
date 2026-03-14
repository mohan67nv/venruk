"""GA-7.2D — Capabilities, Explainability, Memory, Platform API migrations.

Completes Platform Core adoption for ALL remaining engines.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.platform import (
    PlatformResult,
    PlatformArtifact,
    PlatformMetrics,
    PlatformVersion,
    PlatformProvenance,
    PlatformConfidence,
    PlatformDiagnostics,
    platform_version_for,
    generate_id,
)

# ══════════════════════════════════════════════════════════════════════════════
# Capabilities Engine
# ══════════════════════════════════════════════════════════════════════════════

from venruk.intelligence.capabilities.capability_models import (
    CAPABILITY_VERSION, CAPABILITY_ENGINE_VERSION,
)

@dataclass(frozen=True)
class CapabilityIdentityV2(PlatformArtifact):
    """Migrated CapabilityIdentity — uses generate_id() for all 3 identity levels.

    Inherits PlatformArtifact for trust metadata propagation.
    """
    logical_id: str = ""
    semantic_id: str = ""
    physical_id: str = ""
    canonical_name: str = ""
    normalized_name: str = ""
    category: str = ""
    tags: tuple[str, ...] = ()
    identity_version: str = CAPABILITY_VERSION

    @property
    def canonical_id(self) -> str:
        return self.logical_id

    @classmethod
    def build(
        cls,
        name: str,
        category: str = "",
        tags: tuple[str, ...] = (),
        file_path: str = "",
        repo_id: str = "",
    ) -> "CapabilityIdentityV2":
        norm = name.lower().replace(" ", "_").replace("-", "_")
        logical = generate_id("cap", category, norm) if category else generate_id("cap", norm)
        semantic = generate_id("caps", *sorted(tags)) if tags else generate_id("caps", norm)
        physical = generate_id("capp", repo_id, file_path, name) if file_path else ""
        return cls(
            logical_id=logical,
            semantic_id=semantic,
            physical_id=physical,
            canonical_name=name,
            normalized_name=norm,
            category=category,
            tags=tags,
            identity_version=CAPABILITY_VERSION,
        )


@dataclass(frozen=True)
class RepositoryCapabilityV2(PlatformResult):
    """Migrated RepositoryCapability — inherits PlatformResult."""
    identity: CapabilityIdentityV2 = field(default_factory=CapabilityIdentityV2)
    status: str = "active"
    description: str = ""
    providers: tuple[str, ...] = ()
    consumers: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    tags: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        name: str,
        category: str = "",
        description: str = "",
        providers: tuple[str, ...] = (),
        consumers: tuple[str, ...] = (),
        evidence: tuple[str, ...] = (),
        tags: tuple[str, ...] = (),
        status: str = "active",
    ) -> "RepositoryCapabilityV2":
        cap_identity = CapabilityIdentityV2.build(name=name, category=category, tags=tags)
        vers = platform_version_for("capabilities", CAPABILITY_VERSION)
        return cls(
            identity=generate_id("rcap", cap_identity.canonical_id),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="capabilities",
                engine_version=CAPABILITY_ENGINE_VERSION,
            ),
            confidence=PlatformConfidence(score=0.9, source="capability-discovery"),
        )

    @property
    def capability_id(self) -> str:
        return self.identity


# ══════════════════════════════════════════════════════════════════════════════
# Explainability Engine
# ══════════════════════════════════════════════════════════════════════════════

from venruk.intelligence.explainability.explainability_models import (
    EXPLAINABILITY_VERSION,
)


@dataclass(frozen=True)
class ConfidenceBreakdownV2:
    """Migrated ConfidenceBreakdown — uses PlatformConfidence per-source."""
    repository_confidence: float = 0.0
    reasoning_confidence: float = 0.0
    correlation_confidence: float = 0.0
    memory_confidence: float = 0.0
    pattern_confidence: float = 0.0
    dna_confidence: float = 0.0
    final_confidence: float = 0.0

    @property
    def as_platform(self) -> PlatformConfidence:
        return PlatformConfidence(
            score=self.final_confidence,
            source="explainability",
            explanation=f"Repo:{self.repository_confidence} Reason:{self.reasoning_confidence}",
        )


@dataclass(frozen=True)
class ExplainabilityRecordV2(PlatformResult):
    """Migrated ExplainabilityRecord — inherits PlatformResult."""
    object_id: str = ""
    object_type: str = ""
    explanation: str = ""
    confidence_breakdown: ConfidenceBreakdownV2 = field(default_factory=ConfidenceBreakdownV2)
    evidence: tuple[str, ...] = ()
    contributing_engines: tuple[str, ...] = ()
    contributing_entities: tuple[str, ...] = ()
    contributing_rules: tuple[str, ...] = ()
    contributing_patterns: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        object_id: str,
        object_type: str,
        explanation: str = "",
        confidence_breakdown: ConfidenceBreakdownV2 | None = None,
        evidence: tuple[str, ...] = (),
    ) -> "ExplainabilityRecordV2":
        vers = platform_version_for("explainability", EXPLAINABILITY_VERSION)
        brkdwn = confidence_breakdown or ConfidenceBreakdownV2()
        return cls(
            identity=generate_id("expl", object_type, object_id),
            version=vers,
            provenance=PlatformProvenance(
                engine_name="explainability",
                engine_version=EXPLAINABILITY_VERSION,
            ),
            confidence=brkdwn.as_platform,
            object_id=object_id,
            object_type=object_type,
            explanation=explanation,
            confidence_breakdown=brkdwn,
            evidence=evidence,
        )

    @property
    def explainability_id(self) -> str:
        return self.identity


# ══════════════════════════════════════════════════════════════════════════════
# Memory Engine — Capability summary (lightweight, avoids full graph migration)
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class MemorySummaryV2(PlatformResult):
    """Migrated memory summary view — key migration for dashboard consumers."""
    repo_id: str = ""
    total_entities: int = 0
    total_edges: int = 0
    scans_merged: int = 0

    @classmethod
    def build(
        cls,
        repo_id: str,
        entities: int = 0,
        edges: int = 0,
        scans: int = 0,
    ) -> "MemorySummaryV2":
        return cls(
            identity=generate_id("mem", repo_id, str(entities), str(scans)),
            repo_id=repo_id,
            total_entities=entities,
            total_edges=edges,
            scans_merged=scans,
        )


# ══════════════════════════════════════════════════════════════════════════════
# Platform API — resolve naming collision
# ══════════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class CanonicalPlatformResult(PlatformResult):
    """
    Canonical platform result — resolves name collision with Platform Core.

    The original PlatformResult in platform_models.py had a name collision
    with venruk.platform.PlatformResult. This class resolves that by
    being the unified platform result that inherits from Platform Core.
    """
    knowledge_context: Any = None
    entity_count: int = 0
    decisions: tuple[Any, ...] = ()
    insights: tuple[Any, ...] = ()
    initiatives: tuple[Any, ...] = ()
    root_causes: tuple[Any, ...] = ()
    capabilities: tuple[Any, ...] = ()
    recommendations: tuple[Any, ...] = ()
    finding_count: int = 0
    attack_path_count: int = 0