"""
PipelineContext — the single shared state object that flows through all stages.

Field ownership per stage (each stage only writes fields it owns):

  DiscoveryStage:
    manifest, ignore_manager, changed_files,
    cached_findings, original_source_files, scan_mode

  ScannerStage:
    scanner_names, scanner_findings

  CorrelationStage:
    findings, correlation_stats

  GraphStage (Phase 3):
    graph, graph_stats, call_site_report

  EnrichmentStage (Phase D1):
    ownership_build_result

  RiskStage (Phase C5 / D2):
    entrypoints, reachability_report, attack_paths, attack_path_summary,
    risk_attribution_report

Construction-time fields (set once by ScanService, treated as read-only
by stages):
  root_path, config, registry, modules, profile, scan_mode, changed_only,
  ai_filter, oss_runners

Diagnostics (any stage can append):
  timings, errors
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.core.config import VenrukConfig
from venruk.core.models import Finding, ProjectManifest, ScanMode
from venruk.plugins.registry import PluginRegistry

if TYPE_CHECKING:
    from venruk.core.ignore import IgnoreManager


@dataclass
class PipelineContext:
    """
    Mutable bag-of-state that travels through every pipeline stage.

    Stages must only mutate the fields documented as their own in the
    module-level docstring above.  Reading any field is always allowed.
    """

    # ── Construction-time inputs (read-only intent) ──────────────────────────
    root_path: Path
    config: VenrukConfig
    registry: PluginRegistry

    # Scan request parameters
    modules: list[str] | None = None
    profile: str | None = None
    scan_mode: ScanMode = ScanMode.QUICK
    changed_only: bool = False
    ai_filter: bool = False
    oss_runners: list[str] | None = None

    # ── Populated by DiscoveryStage ───────────────────────────────────────────
    manifest: ProjectManifest | None = None
    # IgnoreManager typed as Any to avoid a heavy import at module level;
    # runtime type is venruk.core.ignore.IgnoreManager.
    ignore_manager: Any = None
    changed_files: list[str] | None = None
    cached_findings: list[Finding] = field(default_factory=list)
    # All source files before cache pruning (used for saving cache after scan)
    original_source_files: list[str] = field(default_factory=list)

    # ── Populated by ScannerStage ─────────────────────────────────────────────
    scanner_names: list[str] = field(default_factory=list)
    # Raw scanner output merged with cached findings.
    # No dedup, no ignore filtering, no correlation applied yet.
    scanner_findings: list[Finding] = field(default_factory=list)

    # ── Populated by CorrelationStage ─────────────────────────────────────────
    # Canonical finding list: deduplicated, ignore-filtered, correlated.
    # This is the authoritative input for all downstream stages (graph,
    # enrichment, risk, reporting).
    findings: list[Finding] = field(default_factory=list)
    # Diagnostic counters set by CorrelationStage.
    # Keys: raw_count, ignored_count, dedup_removed, root_causes_created,
    #       final_count
    correlation_stats: dict[str, int] = field(default_factory=dict)

    # ── Populated by GraphStage ───────────────────────────────────────────────
    # Runtime type is venruk.intelligence.graph.KnowledgeGraph.
    # Typed as Any to avoid a heavy import at module level and to prevent
    # circular-import chains through the intelligence sub-package.
    # All downstream consumers (EnrichmentStage, RiskStage, ReportingStage)
    # receive a fully-built KnowledgeGraph here.
    graph: Any = None
    # Diagnostic counters set by GraphStage.
    # Keys: nodes, edges, ast_files_parsed, findings_injected
    graph_stats: dict[str, int] = field(default_factory=dict)
    # CallSiteReport produced by PythonGraphBuilder during the AST pass.
    # Runtime type is venruk.intelligence.callsite.CallSiteReport.
    # Typed as Any to avoid heavy intelligence sub-package imports here.
    call_site_report: Any = None

    # ── Populated by EnrichmentStage (Phase D1) ──────────────────────────────
    # OwnershipBuildResult from OwnershipGraphBuilder.build().
    # Runtime type: venruk.intelligence.ownership_graph.OwnershipBuildResult.
    # None until EnrichmentStage runs (or if the graph is unavailable).
    ownership_build_result: Any = None

    # ── Populated by RiskStage (Phase C5) ────────────────────────────────────
    # Entrypoint records detected from the graph (list[Entrypoint]).
    entrypoints: Any = None
    # Full ReachabilityReport produced by ReachabilityAnalyzer.
    # Runtime type is venruk.intelligence.reachability_models.ReachabilityReport.
    reachability_report: Any = None
    # Deterministically-ordered list[AttackPath] from AttackPathBuilder.
    attack_paths: Any = None
    # BuildSummary from AttackPathBuilder.build().
    # Runtime type is venruk.intelligence.attack_path_builder.BuildSummary.
    attack_path_summary: Any = None

    # ── Populated by RiskStage (Phase D2) ────────────────────────────────────
    # RiskAttributionReport from RiskAttributionEngine.calculate_risk_report().
    # Runtime type: venruk.intelligence.risk_attribution_models.RiskAttributionReport.
    # None until RiskStage runs or if the graph is unavailable.
    # NOTE: this report covers context.findings only (scanner findings).
    # ScanResult.metadata["risk_attribution"] covers all_findings (incl tech-debt).
    risk_attribution_report: Any = None

    # ── Diagnostics (any stage may write) ────────────────────────────────────
    # Stage name → wall-clock seconds
    timings: dict[str, float] = field(default_factory=dict)
    # Non-fatal errors; stages should append here instead of raising for
    # recoverable conditions (e.g. a single scanner failing).
    errors: list[str] = field(default_factory=list)
    # P1.4: per-stage execution diagnostics written by ScanPipeline.execute().
    # Each entry: {duration_ms: float, status: "success" | "failed"}.
    # Written even for stages that raise (with status="failed"), enabling
    # ScanService to surface the data in metadata["pipeline"].
    stage_diagnostics: dict[str, dict] = field(default_factory=dict)

    # ── Backward-compat property ──────────────────────────────────────────────
    @property
    def raw_findings(self) -> list[Finding]:
        """
        Deprecated alias for ``findings``.

        Before Phase 2 (CorrelationStage extraction), ScannerStage wrote
        the fully-processed list here.  Now CorrelationStage owns the
        canonical list via ``findings``.  Any code that still reads
        ``raw_findings`` will receive the same correlated output.

        Use ``scanner_findings`` if you need the pre-correlation list.
        Use ``findings`` for all post-correlation consumers.
        """
        return self.findings

    @raw_findings.setter
    def raw_findings(self, value: list[Finding]) -> None:
        """Deprecated setter — writes through to ``findings``."""
        self.findings = value
