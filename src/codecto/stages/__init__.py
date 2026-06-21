"""
Stages package — concrete PipelineStage implementations.

Phase 1 stages (extracted from the legacy Orchestrator):
  - DiscoveryStage    Project discovery, ignore rules, changed-file
                      filtering, and cache restoration.
  - ScannerStage      Plugin loading, module resolution, parallel scanner
                      execution, and cache persistence.

Phase 2 stages:
  - CorrelationStage  Ignore filtering, deduplication, and root-cause
                      correlation.  Produces context.findings — the
                      canonical list consumed by all downstream stages.

Phase 3 / B2 stages:
  - GraphStage        KnowledgeGraph creation, AST parsing, canonical
                      file-node injection with alias migration, and
                      rule_id-based node-type discrimination.  Sole owner
                      of file-node identity.  Produces context.graph and
                      context.graph_stats.

Future stages (Phase 4+):
  - EnrichmentStage
  - RiskStage
  - ReportingStage
"""

from codecto.stages.correlation import CorrelationStage
from codecto.stages.discovery import DiscoveryStage
from codecto.stages.graph import GraphStage
from codecto.stages.scanning import ScannerStage

__all__ = [
    "CorrelationStage",
    "DiscoveryStage",
    "GraphStage",
    "ScannerStage",
]
