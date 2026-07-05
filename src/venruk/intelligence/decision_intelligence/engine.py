"""Deprecated shim — authority moved to venruk.reasoning.comparative_decision."""
from __future__ import annotations

import warnings

from venruk.reasoning.comparative_decision import DecisionIntelligenceEngine

warnings.warn(
    "venruk.intelligence.decision_intelligence.engine is deprecated; "
    "use venruk.reasoning.comparative_decision",
    DeprecationWarning,
    stacklevel=2,
)

__all__ = ["DecisionIntelligenceEngine"]
