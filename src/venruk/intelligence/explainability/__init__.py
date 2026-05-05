"""
GA-7E Engineering Explainability Platform — public package interface.

This package provides the transparency layer that connects every existing
engine. After GA-7E, every recommendation, capability, decision, correlation,
initiative, and engineering insight must be explainable, traceable,
reproducible, and auditable.

Architectural position
----------------------
  Engineering Intelligence Platform (GA-7D)
            ↓
  Explainability Platform (GA-7E)             ← this package
    ├── ExplainabilityRecord
    ├── EvidenceGraph + EvidenceGraphNode
    ├── RootCauseTrace
    ├── ConfidenceBreakdown
    ├── ExplanationEngine
    ├── RootCauseTracer
    ├── ConfidenceAggregator
    └── ExplainabilityEngine (orchestrator)

Consumer-facing entry point
----------------------------
  from venruk.intelligence.explainability import ExplainabilityEngine

  engine = ExplainabilityEngine()
  exp = engine.explain("capability", cap_id, platform_result)
  trace = engine.why("recommendation", rec_id, platform_result)
  breakdown = engine.confidence_breakdown(reasoning=0.85, memory=0.90)
"""
from venruk.intelligence.explainability.confidence import ConfidenceAggregator
from venruk.intelligence.explainability.engine import ExplainabilityEngine
from venruk.intelligence.explainability.evidence_graph import (
    EvidenceGraph,
    EvidenceGraphEdge,
    EvidenceGraphNode,
    EvidenceGraphSnapshot,
)
from venruk.intelligence.explainability.explain import ExplanationEngine
from venruk.intelligence.explainability.explainability_models import (
    EXPLAINABILITY_VERSION,
    ConfidenceBreakdown,
    ContributingEngines,
    ExplainabilityRecord,
    RootCauseTrace,
)
from venruk.intelligence.explainability.trace import RootCauseTracer

__all__ = [
    # Version
    "EXPLAINABILITY_VERSION",
    # Core models
    "ExplainabilityRecord",
    "ConfidenceBreakdown",
    "ContributingEngines",
    "RootCauseTrace",
    # Evidence graph
    "EvidenceGraphNode",
    "EvidenceGraphEdge",
    "EvidenceGraph",
    "EvidenceGraphSnapshot",
    # Engines
    "ExplanationEngine",
    "RootCauseTracer",
    "ConfidenceAggregator",
    # Orchestrator
    "ExplainabilityEngine",
]