"""
GA-6C Engineering Evolution Intelligence.

Transforms isolated engineering analysis into continuous Engineering
Evolution Intelligence by comparing snapshots across multiple scans.

Semantic contract
-----------------
  Knowledge     answers: "What exists?"          (GA-5D)
  Reasoning     answers: "What does it mean?"    (GA-6A)
  Correlation   answers: "Why is it happening?"  (GA-6B)
  Evolution     answers: "Where is it going?"    (GA-6C)  ← this package

Key entry points
----------------
  snapshot_from_platform()  — build an EvolutionSnapshot from platform outputs
  EvolutionEngine.analyze() — analyze a series of snapshots
  compute_delta()           — diff two consecutive snapshots
"""
from venruk.intelligence.evolution.diagnostics import EvolutionDiagnostics
from venruk.intelligence.evolution.diff import compute_delta, snapshot_from_platform
from venruk.intelligence.evolution.engine import EvolutionEngine
from venruk.intelligence.evolution.metrics import EvolutionMetrics
from venruk.intelligence.evolution.models import (
    EVOLUTION_DIMENSIONS,
    EVOLUTION_VERSION,
    EvolutionDelta,
    EvolutionSnapshot,
    RepositoryEvolution,
    RepositoryTrend,
    TrendConfidence,
    TrendDirection,
    TrendEvidence,
)

__all__ = [
    # Version
    "EVOLUTION_VERSION",
    "EVOLUTION_DIMENSIONS",
    # Engine
    "EvolutionEngine",
    # Factory + diff
    "snapshot_from_platform",
    "compute_delta",
    # Core models
    "EvolutionSnapshot",
    "EvolutionDelta",
    "TrendDirection",
    "TrendConfidence",
    "TrendEvidence",
    "RepositoryTrend",
    "EvolutionMetrics",
    "RepositoryEvolution",
    # Diagnostics
    "EvolutionDiagnostics",
]
