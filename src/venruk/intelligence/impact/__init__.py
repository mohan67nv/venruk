"""
GA-7F Engineering Impact & Change Simulation Platform — public API.

This package provides deterministic impact analysis and what-if change
simulation. It answers "What happens if this entity changes?" before
any code is modified.

Architectural position
----------------------
  Engineering Intelligence Platform (GA-7D)
            ↓
  Engineering Impact Platform (GA-7F)         ← this package
    ├── ImpactAnalysis
    ├── BlastRadius
    ├── SimulationResult
    ├── ImpactEngine
    ├── SimulationEngine
    └── ImpactPlatform (orchestrator)

Consumer-facing entry point
----------------------------
  from venruk.intelligence.impact import ImpactPlatform

  platform = ImpactPlatform()
  analysis = platform.impact("lid.123", result, memory, catalog)
  sim = platform.simulate_change("lid.123", "modify", result, memory, catalog)
  print(analysis.blast_radius.level)  # CRITICAL / HIGH / MEDIUM / LOW
"""
from venruk.intelligence.impact.engine import ImpactPlatform
from venruk.intelligence.impact.impact import ImpactEngine
from venruk.intelligence.impact.impact_models import (
    IMPACT_VERSION,
    BlastRadius,
    BlastRadiusLevel,
    ChangeType,
    ImpactAnalysis,
    SimulationResult,
)
from venruk.intelligence.impact.simulation import SimulationEngine

__all__ = [
    "IMPACT_VERSION",
    "ImpactAnalysis",
    "BlastRadius",
    "BlastRadiusLevel",
    "ChangeType",
    "SimulationResult",
    "ImpactEngine",
    "SimulationEngine",
    "ImpactPlatform",
]