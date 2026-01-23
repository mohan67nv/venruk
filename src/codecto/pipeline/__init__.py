"""
Pipeline package — composable, stage-based scan execution.

Replaces the monolithic Orchestrator with a staged pipeline where each stage
has a single responsibility and communicates through a shared PipelineContext.

Phase 1 introduces:
  - PipelineStage   protocol (base.py)
  - PipelineContext dataclass (context.py)
  - ScanPipeline    coordinator (pipeline.py)

Stages added in Phase 1:
  - DiscoveryStage  (stages/discovery.py)
  - ScannerStage    (stages/scanning.py)
"""

from codecto.pipeline.base import PipelineStage
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline

__all__ = [
    "PipelineContext",
    "PipelineStage",
    "ScanPipeline",
]
