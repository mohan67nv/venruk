"""
Y35 — Reasoning layer public API (ENG-0200).

Re-exports from dedicated modules. Import from here for stable interfaces.
"""
from __future__ import annotations

from venruk.reasoning.coordinator import ReasoningCoordinator, get_reasoning_coordinator
from venruk.reasoning.comparative_decision import DecisionIntelligenceEngine
from venruk.reasoning.decision_intelligence import DecisionIntelligenceEngineV2, ScoredDecision
from venruk.reasoning.explainability import (
    AIConclusion,
    EvidenceRef,
    EvidenceTrail,
    Explanation,
    ExplainabilityEngine,
)
from venruk.reasoning.prediction_engine import PredictionEngine, ScoredPrediction
from venruk.reasoning.result import ReasoningResult
from venruk.reasoning.runtime import ReasoningRuntime
from venruk.reasoning.scenario_engine import ScenarioEngine, ScenarioPath

__all__ = [
    "ReasoningCoordinator",
    "get_reasoning_coordinator",
    "ReasoningRuntime",
    "ReasoningResult",
    "DecisionIntelligenceEngine",
    "DecisionIntelligenceEngineV2",
    "ScoredDecision",
    "PredictionEngine",
    "ScoredPrediction",
    "ScenarioEngine",
    "ScenarioPath",
    "AIConclusion",
    "EvidenceRef",
    "EvidenceTrail",
    "Explanation",
    "ExplainabilityEngine",
]
