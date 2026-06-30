"""
Y35 — Reasoning layer public API.

Re-exports from the dedicated modules. Import from here for stable interfaces.
"""
from __future__ import annotations

from venruk.reasoning.prediction_engine import PredictionEngine, ScoredPrediction
from venruk.reasoning.explainability import (
    AIConclusion,
    EvidenceRef,
    EvidenceTrail,
    Explanation,
    ExplainabilityEngine,
)
from venruk.reasoning.decision_intelligence import (
    DecisionIntelligenceEngineV2,
    ScoredDecision,
)

__all__ = [
    "PredictionEngine",
    "ScoredPrediction",
    "AIConclusion",
    "EvidenceRef",
    "EvidenceTrail",
    "Explanation",
    "ExplainabilityEngine",
    "DecisionIntelligenceEngineV2",
    "ScoredDecision",
]
