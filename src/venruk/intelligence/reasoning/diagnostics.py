"""ReasoningDiagnostics and ReasoningResult — outputs of a reasoning run."""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime

from venruk.intelligence.reasoning.models import (
    REASONING_VERSION,
    DecisionPriority,
    EngineeringAction,
    EngineeringDecision,
    EngineeringInsight,
)
from venruk.intelligence.reasoning.metrics import ReasoningMetrics


@dataclass(frozen=True)
class ReasoningDiagnostics:
    """
    Per-run diagnostics for the ReasoningEngine.

    Captures which rules ran, which fired decisions, which were skipped,
    and any warnings or errors encountered during reasoning.

    Trust Review: full audit trail of reasoning provenance.
    """
    rules_applied: tuple[str, ...] = ()
    rules_fired: tuple[str, ...] = ()
    rules_skipped: tuple[str, ...] = ()
    rules_errored: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()

    @property
    def is_complete(self) -> bool:
        return len(self.rules_errored) == 0

    @property
    def rule_coverage(self) -> float:
        """Fraction of applied rules that fired at least one decision."""
        if not self.rules_applied:
            return 0.0
        return len(self.rules_fired) / len(self.rules_applied)


@dataclass(frozen=True)
class ReasoningResult:
    """
    Complete, immutable output of a ReasoningEngine run.

    This is the canonical object passed to downstream consumers:
    AI Copilot, Compliance Intelligence, Engineering Automation,
    Knowledge Reuse Engine.

    Fields
    ------
    scan_id:            Source scan this reasoning is based on.
    decisions:          All EngineeringDecision objects produced.
    insights:           Synthesized EngineeringInsight objects.
    actions:            Flattened EngineeringAction objects (from all decisions).
    metrics:            ReasoningMetrics snapshot.
    diagnostics:        Per-rule diagnostics.
    reasoning_version:  Schema version.
    produced_at:        UTC timestamp.
    """
    scan_id: str
    decisions: tuple[EngineeringDecision, ...] = ()
    insights: tuple[EngineeringInsight, ...] = ()
    actions: tuple[EngineeringAction, ...] = ()
    metrics: ReasoningMetrics = field(default_factory=ReasoningMetrics)
    diagnostics: ReasoningDiagnostics = field(default_factory=ReasoningDiagnostics)
    reasoning_version: str = REASONING_VERSION
    produced_at: datetime | None = None

    @property
    def decision_count(self) -> int:
        return len(self.decisions)

    @property
    def insight_count(self) -> int:
        return len(self.insights)

    @property
    def action_count(self) -> int:
        return len(self.actions)

    @property
    def is_empty(self) -> bool:
        return len(self.decisions) == 0

    @property
    def high_priority_decisions(self) -> tuple[EngineeringDecision, ...]:
        return tuple(
            d for d in self.decisions
            if d.priority in (DecisionPriority.CRITICAL, DecisionPriority.HIGH)
        )

    @property
    def decisions_by_type(self) -> dict[str, list[EngineeringDecision]]:
        result: dict[str, list[EngineeringDecision]] = {}
        for d in self.decisions:
            result.setdefault(d.decision_type.value, []).append(d)
        return result

    def summary(self) -> str:
        return (
            f"ReasoningResult(scan_id={self.scan_id!r}, "
            f"decisions={self.decision_count}, "
            f"insights={self.insight_count}, "
            f"actions={self.action_count}, "
            f"high_priority={len(self.high_priority_decisions)})"
        )
