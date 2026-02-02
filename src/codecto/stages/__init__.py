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
                      of file-node identity.  Produces context.graph,
                      context.graph_stats, and context.call_site_report.

Phase D1 stages:
  - EnrichmentStage   Ownership resolution and ownership graph construction.
                      Calls OwnershipEngine and OwnershipGraphBuilder.
                      Produces context.ownership_build_result.
                      Pipeline position: after GraphStage, before RiskStage.

Phase C5 stages:
  - RiskStage         Reachability analysis and attack-path materialization.
                      Runs EntrypointDetector, ReachabilityAnalyzer, and
                      AttackPathBuilder.  Produces context.entrypoints,
                      context.reachability_report, context.attack_paths,
                      and context.attack_path_summary.

Future stages (Phase 6+):
  - ReportingStage
"""

from codecto.stages.correlation import CorrelationStage
from codecto.stages.discovery import DiscoveryStage
from codecto.stages.enrichment import EnrichmentStage
from codecto.stages.graph import GraphStage
from codecto.stages.risk import RiskStage
from codecto.stages.scanning import ScannerStage

__all__ = [
    "CorrelationStage",
    "DiscoveryStage",
    "EnrichmentStage",
    "GraphStage",
    "RiskStage",
    "ScannerStage",
]
