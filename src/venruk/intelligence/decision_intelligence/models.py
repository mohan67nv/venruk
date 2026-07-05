"""Back-compat re-export — canonical models live in ``venruk.reasoning.decision_models`` (ADR-009 / V-02)."""
from __future__ import annotations

from venruk.reasoning.decision_models import (
    DECISION_INTELLIGENCE_VERSION,
    ComparativeDecision,
    DecisionOption,
)

__all__ = [
    "DECISION_INTELLIGENCE_VERSION",
    "ComparativeDecision",
    "DecisionOption",
]
