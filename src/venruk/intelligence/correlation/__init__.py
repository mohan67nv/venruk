"""
GA-6B Multi-Signal Correlation Engine.

Combines multiple engineering signals into deterministic root-cause analysis
and engineering initiatives.

Architectural position
----------------------
  Engineering Reasoning Engine (GA-6A) → EngineeringDecision[]
      ↓
  Multi-Signal Correlation Engine (GA-6B)   ← this package
      ↓
  CorrelationResult
    correlations   — signal co-occurrences
    root_causes    — inferred root causes
    clusters       — thematic root cause groups
    initiatives    — engineering programs
      ↓
  AI Copilot / Compliance Reporting / Engineering Programs (future)

Semantic contract
-----------------
  Reasoning    produces: "What does it mean?" (per signal)
  Correlation  produces: "Why is it happening?" (root causes)
  Initiative   produces: "What program should we run?"
"""
from venruk.intelligence.correlation.engine import CorrelationEngine
from venruk.intelligence.correlation.models import (
    CORRELATION_VERSION,
    Correlation,
    CorrelationEvidence,
    CorrelationMetrics,
    CorrelationResult,
    CorrelationType,
    EngineeringInitiative,
    InitiativeImpact,
    InitiativePriority,
    RootCause,
    RootCauseCluster,
)
from venruk.intelligence.correlation.strategies import (
    ArchitecturalRiskStrategy,
    BusFactorSecurityStrategy,
    ComplianceRiskStrategy,
    CorrelationStrategy,
    DEFAULT_STRATEGIES,
    SystemicRiskStrategy,
    TechnicalDebtClusterStrategy,
)

__all__ = [
    # Version
    "CORRELATION_VERSION",
    # Engine
    "CorrelationEngine",
    # Core models
    "CorrelationType",
    "CorrelationEvidence",
    "Correlation",
    "RootCause",
    "RootCauseCluster",
    "InitiativePriority",
    "InitiativeImpact",
    "EngineeringInitiative",
    "CorrelationMetrics",
    "CorrelationResult",
    # Strategies
    "CorrelationStrategy",
    "DEFAULT_STRATEGIES",
    "BusFactorSecurityStrategy",
    "TechnicalDebtClusterStrategy",
    "ArchitecturalRiskStrategy",
    "ComplianceRiskStrategy",
    "SystemicRiskStrategy",
]
