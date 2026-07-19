"""ENG-0200 — Reasoning result bundle (Sprint 3)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.intelligence.decision_intelligence.models import ComparativeDecision
from venruk.reasoning.decision_intelligence import ScoredDecision
from venruk.reasoning.prediction_engine import ScoredPrediction
from venruk.reasoning.scenario_engine import ScenarioPath

REASONING_RESULT_VERSION = "reasoning-result/1.0"


@dataclass(frozen=True)
class ReasoningResult:
    """Immutable output of ReasoningCoordinator.reason()."""

    trace_id: str
    strategy_id: str
    comparative_decisions: tuple[ComparativeDecision, ...] = ()
    scored_decisions: tuple[ScoredDecision, ...] = ()
    predictions: tuple[ScoredPrediction, ...] = ()
    scenarios: tuple[ScenarioPath, ...] = ()
    recommendations: tuple[dict[str, Any], ...] = ()
    governance_passed: bool = True
    governance_notes: tuple[str, ...] = ()
    version: str = REASONING_RESULT_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "strategy_id": self.strategy_id,
            "comparative_decisions": [d.to_dict() for d in self.comparative_decisions],
            "scored_decisions": [d.to_dict() for d in self.scored_decisions],
            "predictions": [p.to_dict() for p in self.predictions],
            "scenarios": [s.to_dict() for s in self.scenarios],
            "recommendations": list(self.recommendations),
            "governance_passed": self.governance_passed,
            "governance_notes": list(self.governance_notes),
            "version": self.version,
        }
