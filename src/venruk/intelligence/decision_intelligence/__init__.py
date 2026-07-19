"""Decision Intelligence — deprecated re-export from reasoning/ (Sprint 3)."""
from __future__ import annotations

import warnings

from venruk.intelligence.decision_intelligence.models import (
    DECISION_INTELLIGENCE_VERSION,
    ComparativeDecision,
    DecisionOption,
)
from venruk.reasoning.comparative_decision import DecisionIntelligenceEngine

warnings.warn(
    "venruk.intelligence.decision_intelligence is deprecated; "
    "use venruk.reasoning.comparative_decision or ReasoningCoordinator",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = [
    "DECISION_INTELLIGENCE_VERSION",
    "ComparativeDecision",
    "DecisionOption",
    "DecisionIntelligenceEngine",
]
