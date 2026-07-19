"""ENG-0212 — Reasoning Observability — trace and audit trail (Sprint 3)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class ReasoningTrace:
    trace_id: str
    strategy_id: str
    started_at: str
    engines_run: list[str] = field(default_factory=list)
    comparative_count: int = 0
    scored_count: int = 0
    prediction_count: int = 0
    scenario_count: int = 0
    governance_passed: bool = True
    completed_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "strategy_id": self.strategy_id,
            "started_at": self.started_at,
            "engines_run": self.engines_run,
            "comparative_count": self.comparative_count,
            "scored_count": self.scored_count,
            "prediction_count": self.prediction_count,
            "scenario_count": self.scenario_count,
            "governance_passed": self.governance_passed,
            "completed_at": self.completed_at,
            "schema": "reasoning_trace/1.0",
        }


class ReasoningObservability:
    """In-memory reasoning trace store (MVP). Gen7: persist to audit plane."""

    def __init__(self) -> None:
        self._traces: list[ReasoningTrace] = []

    def start_trace(self, strategy_id: str) -> ReasoningTrace:
        trace = ReasoningTrace(
            trace_id=f"rtrace-{uuid.uuid4().hex[:12]}",
            strategy_id=strategy_id,
            started_at=datetime.now(UTC).isoformat(),
        )
        self._traces.append(trace)
        return trace

    def complete_trace(self, trace: ReasoningTrace) -> ReasoningTrace:
        trace.completed_at = datetime.now(UTC).isoformat()
        return trace

    def recent_traces(self, *, limit: int = 20) -> list[ReasoningTrace]:
        return self._traces[-limit:]

    def last_trace(self) -> ReasoningTrace | None:
        return self._traces[-1] if self._traces else None


_observability: ReasoningObservability | None = None


def get_reasoning_observability() -> ReasoningObservability:
    global _observability
    if _observability is None:
        _observability = ReasoningObservability()
    return _observability


def reset_reasoning_observability() -> None:
    global _observability
    _observability = None
