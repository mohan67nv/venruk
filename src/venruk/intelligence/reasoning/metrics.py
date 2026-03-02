"""ReasoningMetrics — performance and coverage metrics for a reasoning run."""
from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class ReasoningMetrics:
    """
    Immutable metrics snapshot for a complete ReasoningEngine run.

    All fields default to zero for safe construction of partial metrics.

    Fields
    ------
    decisions_count:                  EngineeringDecisions produced.
    insights_count:                   EngineeringInsights synthesized.
    actions_count:                    EngineeringActions emitted.
    rules_applied:                    Total rules evaluated.
    rules_fired:                      Rules that produced >= 1 decision.
    rules_skipped:                    Rules that returned applies_to=False.
    rules_errored:                    Rules that raised exceptions.
    reasoning_time_ms:                Wall-clock time (ms).
    knowledge_entities_consumed:      Entities read from context.
    knowledge_relationships_consumed: Relationships read from context.
    high_priority_decisions:          Decisions with CRITICAL or HIGH priority.
    """
    decisions_count: int = 0
    insights_count: int = 0
    actions_count: int = 0
    rules_applied: int = 0
    rules_fired: int = 0
    rules_skipped: int = 0
    rules_errored: int = 0
    reasoning_time_ms: float = 0.0
    knowledge_entities_consumed: int = 0
    knowledge_relationships_consumed: int = 0
    high_priority_decisions: int = 0
