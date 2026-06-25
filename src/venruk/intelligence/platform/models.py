"""
GA-7A Engineering Intelligence Orchestrator — domain models.

This module defines the public-facing data contracts for the orchestrator:
  OrchestratorConfig    — construction-time tuning knobs.
  IntelligenceSummary   — single-object consumer-facing result.
  PlatformVersions      — aggregated version snapshot for auditability.

Design contracts
----------------
All models are frozen (immutable).
The orchestrator never modifies any downstream model.
Consumers receive identical objects on repeated calls (lazy cache).

Architecture position
---------------------
  Every downstream engine (GA-5C, GA-5D, GA-6A, GA-6B, GA-6C)
      ↓
  EngineeringIntelligenceOrchestrator (GA-7A)
      ↓
  IntelligenceSummary   ← this module
      ↓
  Dashboard / CLI / REST / AI Copilot / IDE plugins

Trust Review (TF-1)
-------------------
Deterministic:   same inputs → same outputs.
Explainable:     every summary field references versioned engine outputs.
Auditable:       PlatformVersions carries all schema version strings.
Immutable:       frozen dataclasses throughout.
Versioned:       PLATFORM_VERSION = "platform/1.0".
Privacy-aware:   scores and counts only; no source code; no PII.
Tenant-neutral:  repository-scoped; no tenant logic.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


PLATFORM_VERSION: str = "platform/1.0"
ORCHESTRATOR_ENGINE_VERSION: str = "orchestrator-engine/1.0"


@dataclass(frozen=True)
class PlatformVersions:
    """
    Aggregated version snapshot for auditability and replay verification.

    Every analysis run carries this record so that consumers can verify
    the schema versions used when the analysis was produced.
    """
    platform_version: str = PLATFORM_VERSION
    knowledge_version: str = ""
    reasoning_version: str = ""
    correlation_version: str = ""
    evolution_version: str = ""
    orchestrator_version: str = ORCHESTRATOR_ENGINE_VERSION


@dataclass(frozen=True)
class OrchestratorConfig:
    """
    Construction-time configuration for EngineeringIntelligenceOrchestrator.

    All fields have safe defaults.  Consumers only override what they need.

    Fields
    ------
    run_reasoning:       whether to execute GA-6A ReasoningEngine.
    run_correlation:     whether to execute GA-6B CorrelationEngine.
    run_evolution:       whether to execute GA-6C EvolutionEngine.
    evolution_snapshots: prior EvolutionSnapshot list for GA-6C.
                         If empty, the orchestrator builds one snapshot
                         from this run's results only (insufficient data).
    scan_id:             explicit scan ID; uses IntelligenceContext.scan_id
                         when not supplied.
    captured_at:         timestamp for the evolution snapshot factory.
    trust_context:       opaque bag for future TF-1 identity / audit.
    """
    run_reasoning: bool = True
    run_correlation: bool = True
    run_evolution: bool = True
    evolution_snapshots: tuple[Any, ...] = ()  # tuple[EvolutionSnapshot, ...]
    scan_id: str = ""
    captured_at: datetime | None = None
    trust_context: dict[str, Any] | None = None


@dataclass(frozen=True)
class IntelligenceSummary:
    """
    The single-object consumer-facing result of an orchestrator run.

    Every field is optional (None = not computed / insufficient data).
    Consumers check ``analysis_complete`` before reading details.

    Fields
    ------
    scan_id:                      source scan.
    produced_at:                  UTC timestamp.
    analysis_complete:            True when all requested engines ran.
    platform_versions:            aggregated version snapshot.
    repository_health_score:      0–10 from RepositoryDNA.
    health_grade:                 "A"-"F" letter grade.
    testing_maturity_level:       "none" / "minimal" / "moderate" / "strong".
    security_maturity_level:      ibid.
    documentation_maturity_level: ibid.
    owner_concentration:          top-owner fraction 0.0–1.0.
    finding_count:                total findings from IntelligenceContext.
    critical_finding_count:       CRITICAL severity findings.
    high_finding_count:           HIGH severity findings.
    decision_count:               GA-6A engineering decisions.
    high_priority_decision_count: HIGH+ decisions.
    correlation_count:            GA-6B correlations detected.
    initiative_count:             GA-6B engineering initiatives.
    root_cause_count:             GA-6B root causes.
    improving_trend_count:        GA-6C improving dimensions.
    degrading_trend_count:        GA-6C degrading dimensions.
    unstable_trend_count:         GA-6C unstable dimensions.
    recurring_issue_count:        GA-6C recurring issues across scans.
    analysis_period_days:         GA-6C period covered.
    """
    scan_id: str = ""
    produced_at: datetime | None = None
    analysis_complete: bool = False
    platform_versions: PlatformVersions | None = None

    # Repository DNA scalars
    repository_health_score: float | None = None
    health_grade: str | None = None
    testing_maturity_level: str | None = None
    security_maturity_level: str | None = None
    documentation_maturity_level: str | None = None
    owner_concentration: float | None = None

    # Query engine scalars
    finding_count: int | None = None
    critical_finding_count: int | None = None
    high_finding_count: int | None = None

    # Reasoning scalars
    decision_count: int | None = None
    high_priority_decision_count: int | None = None

    # Correlation scalars
    correlation_count: int | None = None
    initiative_count: int | None = None
    root_cause_count: int | None = None

    # Evolution scalars
    improving_trend_count: int | None = None
    degrading_trend_count: int | None = None
    unstable_trend_count: int | None = None
    recurring_issue_count: int | None = None
    analysis_period_days: float | None = None

    @property
    def health_score_str(self) -> str:
        if self.repository_health_score is None:
            return "N/A"
        return f"{self.repository_health_score:.1f}/10.0 ({self.health_grade or '?'})"
