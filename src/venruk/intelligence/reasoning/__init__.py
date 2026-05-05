"""
Engineering Reasoning Engine — GA-6A.

The first engine that reasons over Engineering Knowledge instead
of collecting it.

Architectural position
----------------------
  Engineering Knowledge Layer (GA-5D)
      ↓  EngineeringKnowledgeContext
  Engineering Reasoning Engine           ← this package
      ↓  ReasoningResult
  AI Copilot / Compliance / Automation (future)

Semantic contract
-----------------
  Knowledge  answers: "What exists?"
  Reasoning  answers: "What does it mean?"
  Decisions  answer:  "What should engineers do?"

Initial deterministic rules (all O(N), no AI)
----------------------------------------------
  OwnerConcentrationRule   Bus-factor warning (> 60% single owner)
  WeakTestingMaturityRule  Testing recommendation (maturity < 30%)
  DocumentationGapRule     Documentation recommendation (maturity < 15%)
  RepositoryHealthRule     Maintenance recommendation (health < 5.0/10)
  SecurityMaturityRule     Security recommendation (maturity < 40%)
  PatternHotspotRule       Architectural recommendation (>= 3 patterns)

Trust review satisfied
----------------------
Deterministic, reproducible, explainable, versioned, auditable, immutable.
"""

from venruk.intelligence.reasoning.diagnostics import (
    ReasoningDiagnostics,
    ReasoningResult,
)
from venruk.intelligence.reasoning.engine import ReasoningEngine
from venruk.intelligence.reasoning.metrics import ReasoningMetrics
from venruk.intelligence.reasoning.models import (
    REASONING_VERSION,
    DecisionConfidence,
    DecisionEvidence,
    DecisionPriority,
    DecisionType,
    EngineeringAction,
    EngineeringDecision,
    EngineeringInsight,
)
from venruk.intelligence.reasoning.rules import (
    DEFAULT_RULES,
    DocumentationGapRule,
    OwnerConcentrationRule,
    PatternHotspotRule,
    ReasoningRule,
    RepositoryHealthRule,
    SecurityMaturityRule,
    WeakTestingMaturityRule,
)

__all__ = [
    # Version
    "REASONING_VERSION",
    # Engine
    "ReasoningEngine",
    # Result + diagnostics
    "ReasoningResult",
    "ReasoningDiagnostics",
    # Metrics
    "ReasoningMetrics",
    # Core models
    "DecisionType",
    "DecisionPriority",
    "DecisionConfidence",
    "DecisionEvidence",
    "EngineeringDecision",
    "EngineeringInsight",
    "EngineeringAction",
    # Rules
    "ReasoningRule",
    "DEFAULT_RULES",
    "OwnerConcentrationRule",
    "WeakTestingMaturityRule",
    "DocumentationGapRule",
    "RepositoryHealthRule",
    "SecurityMaturityRule",
    "PatternHotspotRule",
]
