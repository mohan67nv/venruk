"""
GA-7D Engineering Intelligence Platform — shared models.

These models support the EngineeringIntelligencePlatform, which is the
single canonical entry point for ALL consumers of Venruk's intelligence
engines.

Design contracts
----------------
All models are frozen (immutable DTOs).
All objects carry platform_api_version for schema evolution.
PlatformResult is the unified output container returned by platform.analyze().

Ten-Year Assessment
-------------------
PlatformResult aggregates results from all engines (GA-4 through GA-7C).
New engines added to the platform simply add new optional fields to this
model — forward-compatible by design. The platform_api_version field
allows consumers to detect which version of the API produced this result.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


PLATFORM_API_VERSION: str = "platform-api/1.0"


# ── Platform configuration ────────────────────────────────────────────────────

@dataclass(frozen=True)
class PlatformConfig:
    """
    Runtime configuration for EngineeringIntelligencePlatform.

    Fields
    ------
    repo_id:             repository identifier.
    run_knowledge:       enable KnowledgeEngine (GA-5D).
    run_reasoning:       enable ReasoningEngine (GA-6A).
    run_correlation:     enable CorrelationEngine (GA-6B).
    run_evolution:       enable EvolutionEngine (GA-6C).
    run_capabilities:    enable RepositoryCapabilityEngine (GA-7C).
    run_memory:          enable RepositoryMemory accumulation.
    scan_id:             optional scan_id override.
    captured_at:         optional timestamp override.
    platform_api_version: schema version.
    """
    repo_id: str = ""
    run_knowledge: bool = True
    run_reasoning: bool = True
    run_correlation: bool = True
    run_evolution: bool = True
    run_capabilities: bool = True
    run_memory: bool = True
    scan_id: str = ""
    captured_at: datetime | None = None
    platform_api_version: str = PLATFORM_API_VERSION


# ── Platform result (unified output) ──────────────────────────────────────────

@dataclass(frozen=True)
class PlatformResult:
    """
    Complete output from EngineeringIntelligencePlatform.analyze().

    This is the single object returned to consumers. It contains all
    intelligence outputs from every engine in the platform.

    Fields
    ------
    repo_id:                    repository identifier.
    scan_id:                    scan that produced this intelligence.
    platform_api_version:       schema version.

    # Repository (GA-4, GA-5)
    repository_health:          health score (0.0-10.0).
    repository_dna:             RepositoryDNA object (GA-5C), or None.
    finding_count:              total findings from scan.
    attack_path_count:          total attack paths.

    # Knowledge (GA-5D)
    knowledge_context:          EngineeringKnowledgeContext object, or None.
    entity_count:               number of knowledge entities.
    relationship_count:         number of knowledge relationships.

    # Memory (GA-7B)
    memory_summary:             RepositoryMemorySummary, or None.
    memory_entity_count:        entities in persistent memory.
    persistent_patterns:        capability patterns seen in 2+ scans.

    # Capability (GA-7C)
    capabilities:               tuple of RepositoryCapability objects.
    capability_count:           number of active capabilities.
    duplicate_reports:          detected duplicate capability reports.
    recommendations:            engineering recommendations.

    # Reasoning (GA-6A)
    decisions:                  tuple of EngineeringDecision objects.
    insights:                   tuple of EngineeringInsight objects.

    # Correlation (GA-6B)
    initiatives:                tuple of EngineeringInitiative objects.
    root_causes:                tuple of RootCause objects.

    # Evolution (GA-6C)
    evolution:                  RepositoryEvolution object, or None.

    # Search / Reuse
    search_results:             last search results (if search() was called).

    # Diagnostics
    errors:                     non-fatal errors encountered.
    warnings:                   non-fatal warnings.
    produced_at:                UTC timestamp.
    analysis_time_ms:           total wall-clock time.

    # Versions (for audit)
    knowledge_version:          GA-5D version.
    reasoning_version:          GA-6A version.
    correlation_version:        GA-6B version.
    evolution_version:          GA-6C version.
    memory_version:             GA-7B version.
    capability_version:         GA-7C version.
    """
    repo_id: str = ""
    scan_id: str = ""
    platform_api_version: str = PLATFORM_API_VERSION

    # Repository
    repository_health: float | None = None
    repository_dna: Any = None
    finding_count: int = 0
    attack_path_count: int = 0

    # Knowledge
    knowledge_context: Any = None
    entity_count: int = 0
    relationship_count: int = 0

    # Memory
    memory_summary: Any = None
    memory_entity_count: int = 0
    persistent_patterns: tuple[str, ...] = ()

    # Capability
    capabilities: tuple[Any, ...] = ()
    capability_count: int = 0
    duplicate_reports: tuple[Any, ...] = ()
    recommendations: tuple[Any, ...] = ()

    # Reasoning
    decisions: tuple[Any, ...] = ()
    insights: tuple[Any, ...] = ()

    # Correlation
    initiatives: tuple[Any, ...] = ()
    root_causes: tuple[Any, ...] = ()

    # Evolution
    evolution: Any = None

    # Search / Reuse
    search_results: tuple[Any, ...] = ()

    # Diagnostics
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    produced_at: datetime | None = None
    analysis_time_ms: float = 0.0

    # Versions
    knowledge_version: str = ""
    reasoning_version: str = ""
    correlation_version: str = ""
    evolution_version: str = ""
    memory_version: str = ""
    capability_version: str = ""

    # ── Convenience properties ─────────────────────────────────────────────

    @property
    def is_empty(self) -> bool:
        return (
            self.finding_count == 0
            and self.entity_count == 0
            and self.capability_count == 0
            and not self.decisions
        )

    @property
    def has_intelligence(self) -> bool:
        return not self.is_empty

    @property
    def recommendation_count(self) -> int:
        return len(self.recommendations)

    @property
    def decision_count(self) -> int:
        return len(self.decisions)

    @property
    def initiative_count(self) -> int:
        return len(self.initiatives)

    @property
    def total_objects_produced(self) -> int:
        return (
            self.entity_count
            + self.capability_count
            + len(self.decisions)
            + len(self.initiatives)
            + len(self.recommendations)
        )


# ── Platform summary (lightweight consumer view) ──────────────────────────────

@dataclass(frozen=True)
class PlatformSummary:
    """
    Lightweight, consumer-facing summary of platform intelligence.

    Intended for dashboards, CLI output, PR comments, and IDE status bars.
    Does NOT include heavy objects — use PlatformResult for full data.

    Fields
    ------
    repo_id:                   repository identifier.
    scan_id:                   current scan identifier.
    health_score:              repository health (0.0-10.0).
    health_label:              "excellent", "good", "fair", "poor", "unknown".
    finding_count:             total findings.
    entity_count:              knowledge entities.
    capability_count:          engineering capabilities.
    decision_count:            engineering decisions.
    initiative_count:          engineering initiatives.
    recommendation_count:      engineering recommendations.
    persistent_pattern_count:  capability patterns seen in 2+ scans.
    duplicate_capabilities:    duplicate capability pairs detected.
    memory_scans_merged:       number of scans merged into memory.
    analysis_time_ms:          total analysis wall-clock time.
    platform_api_version:      schema version.
    produced_at:               UTC timestamp.
    """
    repo_id: str = ""
    scan_id: str = ""
    health_score: float | None = None
    health_label: str = "unknown"
    finding_count: int = 0
    entity_count: int = 0
    capability_count: int = 0
    decision_count: int = 0
    initiative_count: int = 0
    recommendation_count: int = 0
    persistent_pattern_count: int = 0
    duplicate_capabilities: int = 0
    memory_scans_merged: int = 0
    analysis_time_ms: float = 0.0
    platform_api_version: str = PLATFORM_API_VERSION
    produced_at: datetime | None = None

    @classmethod
    def from_result(cls, result: PlatformResult) -> "PlatformSummary":
        health = result.repository_health
        if health is None:
            label = "unknown"
        elif health >= 8.0:
            label = "excellent"
        elif health >= 6.0:
            label = "good"
        elif health >= 4.0:
            label = "fair"
        else:
            label = "poor"

        ms = result.memory_summary
        return cls(
            repo_id=result.repo_id,
            scan_id=result.scan_id,
            health_score=health,
            health_label=label,
            finding_count=result.finding_count,
            entity_count=result.entity_count,
            capability_count=result.capability_count,
            decision_count=len(result.decisions),
            initiative_count=len(result.initiatives),
            recommendation_count=len(result.recommendations),
            persistent_pattern_count=len(result.persistent_patterns),
            duplicate_capabilities=len(result.duplicate_reports),
            memory_scans_merged=getattr(ms, "scans_merged", 0) if ms else 0,
            analysis_time_ms=result.analysis_time_ms,
            produced_at=result.produced_at,
        )

    @property
    def has_issues(self) -> bool:
        return self.finding_count > 0

    @property
    def has_capabilities(self) -> bool:
        return self.capability_count > 0