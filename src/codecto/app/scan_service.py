"""
ScanService — the application-layer entry point for running a full scan.

CLI commands, CI adapters, and (in future) the API server should call
ScanService rather than constructing an Orchestrator directly.

Current pipeline (Phase D1):
  DiscoveryStage → ScannerStage → CorrelationStage → GraphStage
    → EnrichmentStage → RiskStage

  1. Builds a PipelineContext from the request parameters.
  2. Runs the ScanPipeline.
  3. Continues with the remaining post-pipeline logic not yet extracted
     to dedicated stages: tech-debt, AI validation, risk attribution,
     and scoring.
  4. Exposes last_manifest and last_graph after a scan so that the legacy
     Orchestrator wrapper can maintain backward-compatible attributes.

Phase D1 additions (additive, backward-compatible)
---------------------------------------------------
- EnrichmentStage is now the fifth pipeline stage (before RiskStage).
- It calls OwnershipEngine.enrich_findings() and OwnershipGraphBuilder.build(),
  populating context.ownership_build_result.
- The inline ownership block (step 4 below) is retained as a no-op safety net
  for findings added *after* the pipeline runs (tech-debt findings etc.).

Phase C5 additions (additive, backward-compatible)
---------------------------------------------------
- RiskStage runs as the sixth pipeline stage.
- context.entrypoints, context.reachability_report, context.attack_paths,
  and context.attack_path_summary are populated before the post-pipeline block.
- The legacy ad-hoc attack-path block (step 6 below) is preserved unchanged
  for full backward compatibility.

Migration note
--------------
In Phase 6+, the tech-debt/ownership/scoring blocks inside scan() will be
extracted to ReportingStage, and this method will shrink to a thin pipeline
executor.
"""

from __future__ import annotations

import time
from pathlib import Path

from codecto.core.config import CodeCTOConfig, load_config
from codecto.core.git import get_repo_name
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    ScanMode,
    ScanResult,
    Severity,
)
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline
from codecto.plugins.registry import PluginRegistry, get_registry
from codecto.stages.correlation import CorrelationStage
from codecto.stages.discovery import DiscoveryStage
from codecto.stages.enrichment import EnrichmentStage
from codecto.stages.graph import GraphStage
from codecto.stages.risk import RiskStage
from codecto.stages.scanning import ScannerStage
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class ScanService:
    """
    Orchestrates a full project scan using the staged pipeline.

    Callers supply only high-level parameters (which modules/profile to run,
    whether to use AI filtering, etc.).  Internal implementation details —
    plugin loading, caching, graph building — are hidden here.

    Attributes (available after scan()):
        last_manifest: The ProjectManifest produced by the last scan.
        last_graph:    The KnowledgeGraph produced by the last scan.
                       Exposed for backward-compat with Orchestrator callers.
    """

    def __init__(
        self,
        root_path: Path | None = None,
        config: CodeCTOConfig | None = None,
        registry: PluginRegistry | None = None,
    ) -> None:
        self.root_path = root_path or Path.cwd()
        self.config = config or load_config(self.root_path)
        self.registry = registry or get_registry()

        # Populated after scan() returns — allows Orchestrator wrapper to keep
        # its backward-compat attributes without re-running discovery.
        self.last_manifest: ProjectManifest | None = None
        self.last_graph = None  # type: ignore[assignment]

    def scan(
        self,
        modules: list[str] | None = None,
        profile: str | None = None,
        scan_mode: ScanMode = ScanMode.QUICK,
        changed_only: bool = False,
        ai_filter: bool = False,
    ) -> ScanResult:
        """
        Run a full scan and return the aggregated ScanResult.

        This method is a drop-in replacement for Orchestrator.run().
        Behaviour and return values are identical.

        Args:
            modules:      Explicit list of scanner names to run.
            profile:      Scan profile (developer / security / devops / …).
            scan_mode:    Quick, full, changed, PR, or watch mode.
            changed_only: Restrict to git-changed files only.
            ai_filter:    Run AI validation on findings after scanning.

        Returns:
            ScanResult with findings, scores, and metadata.
        """
        start_time = time.time()

        # ── 1. Staged pipeline: Discovery → Scanner → Correlation → Graph ─────
        context = PipelineContext(
            root_path=self.root_path,
            config=self.config,
            registry=self.registry,
            modules=modules,
            profile=profile,
            scan_mode=scan_mode,
            changed_only=changed_only,
            ai_filter=ai_filter,
        )

        pipeline = ScanPipeline([
            DiscoveryStage(self.config),
            ScannerStage(self.config),
            CorrelationStage(),
            GraphStage(),
            EnrichmentStage(),
            RiskStage(),
        ])
        context = pipeline.execute(context)

        # Surface pipeline results; expose for backward-compat attributes
        manifest = context.manifest
        self.last_manifest = manifest
        self.last_graph = context.graph
        graph = context.graph

        # Working findings list — starts from the correlated canonical set.
        # Tech-debt, AI validation, and ownership may append or filter.
        all_findings: list[Finding] = list(context.findings)

        # Accumulates arbitrary metadata surfaced in the final ScanResult.
        scan_metadata: dict = {}

        # ── 2. Tech Debt Predictor (future: EnrichmentStage) ──────────────────
        from codecto.intelligence.tech_debt import TechDebtPredictor

        logger.info("Running Tech Debt Predictor...")
        td_report = TechDebtPredictor(graph).predict()

        for gc in td_report.god_classes:
            all_findings.append(Finding(
                id=f"ARCH-GOD-{gc['id']}",
                title=f"God Class: {gc['title']}",
                description=(
                    f"{gc['type']} has excessive complexity with "
                    f"{gc['out_degree']} outbound calls and "
                    f"{gc['in_degree']} inbound dependencies."
                ),
                severity=Severity.HIGH,
                category=FindingCategory.ARCHITECTURE,
                confidence=ConfidenceLevel.HIGH,
                location=Location(
                    file_path=gc['title'], start_line=1, end_line=1, snippet=""
                ),
                rule_id="ARCH-GOD-CLASS",
                scanner="tech-debt",
                cwe_id="",
                owasp_id="",
            ))

        for cp in td_report.chokepoints:
            all_findings.append(Finding(
                id=f"ARCH-CHOKE-{cp['id']}",
                title=f"High-Risk Chokepoint: {cp['title']}",
                description=(
                    f"This {cp['type']} is depended upon by "
                    f"{cp['blast_radius']} components but contains a "
                    f"vulnerability: {cp['vulnerability']}."
                ),
                severity=Severity.CRITICAL,
                category=FindingCategory.ARCHITECTURE,
                confidence=ConfidenceLevel.HIGH,
                location=Location(
                    file_path=cp['title'], start_line=1, end_line=1, snippet=""
                ),
                rule_id="ARCH-CHOKEPOINT",
                scanner="tech-debt",
                cwe_id="",
                owasp_id="",
            ))

        # ── 3. AI Validation (future: EnrichmentStage) ────────────────────────
        if ai_filter:
            all_findings = self._run_validation_pipeline(all_findings, graph)

        # ── 4. Ownership Engine (post-pipeline pass for tech-debt findings) ─────
        # EnrichmentStage already resolved ownership for context.findings.
        # This pass handles any tech-debt / arch findings appended in step 2.
        # graph=None: OwnershipGraphBuilder already built the graph in
        # EnrichmentStage; we only need finding.owner + metadata here.
        from codecto.intelligence.ownership import OwnershipEngine

        logger.info("Running Ownership Engine (post-pipeline pass)...")
        OwnershipEngine(str(self.root_path)).enrich_findings(all_findings, graph=None)

        # ── 5. Risk Attribution ───────────────────────────────────────────────
        # context.risk_attribution_report (Phase D2) contains the enriched
        # RiskAttributionReport covering context.findings + reachability.
        # The legacy call below is kept for all_findings (which includes
        # tech-debt findings appended in step 2 above).  ScanResult consumers
        # that read scan_metadata["risk_attribution"] continue to receive the
        # exact same dict structure — backward compatibility is guaranteed.
        from codecto.intelligence.risk_attribution import RiskAttributionEngine

        logger.info("Running Risk Attribution Engine...")
        risk_attribution = RiskAttributionEngine(graph).calculate_risk(all_findings)
        scan_metadata["risk_attribution"] = risk_attribution

        # ── 6. Reachability / Attack Paths (future: RiskStage) ────────────────
        logger.info("Exporting Knowledge Graph...")
        entry_points = [GraphIdResolver.format_file_id("src/codecto/cli/app.py")]
        attack_paths = graph.find_attack_paths(entry_points)

        reachable_vuln_ids = {path[-1] for path in attack_paths if path}
        for finding in all_findings:
            if finding.category in (FindingCategory.SECURITY, FindingCategory.DEPENDENCY):
                if finding.id not in reachable_vuln_ids:
                    finding.description += (
                        "\n\n[REACHABILITY] Note: This finding does not appear "
                        "to be reachable from standard application entry points."
                    )
                    finding.severity = Severity.LOW

        logger.info(
            "knowledge_graph_complete",
            nodes=graph.graph.number_of_nodes(),
            edges=graph.graph.number_of_edges(),
            attack_paths=len(attack_paths),
        )

        # ── 7. Scoring + final ScanResult (future: ReportingStage) ───────────
        from codecto.scoring.engine import calculate_scores

        scores = calculate_scores(all_findings)
        duration = time.time() - start_time

        result = ScanResult(
            project_name=get_repo_name(self.root_path) or self.root_path.name,
            timestamp=ScanResult().timestamp,
            duration_seconds=round(duration, 2),
            findings=all_findings,
            scores=scores,
            scanners_run=context.scanner_names,
            scan_mode=context.scan_mode,
            profile=profile,
            files_scanned=len(context.original_source_files),
            lines_scanned=manifest.line_count if manifest else 0,
            languages_detected=list(manifest.languages.keys()) if manifest else [],
            frameworks_detected=manifest.frameworks if manifest else [],
            metadata=scan_metadata,
        )

        logger.info(
            "scan_complete",
            duration=f"{duration:.2f}s",
            findings=len(all_findings),
            score=scores.overall_score,
            grade=scores.grade.value,
            pipeline_timings=context.timings,
        )

        return result

    # ── Private helpers ───────────────────────────────────────────────────────

    def _run_validation_pipeline(
        self,
        findings: list[Finding],
        graph,  # KnowledgeGraph, typed loosely to avoid circular import
    ) -> list[Finding]:
        """Run AI-based false-positive validation (unchanged from Orchestrator)."""
        import os

        from codecto.ai.providers import DeepSeekProvider, GLMProvider, LocalProvider
        from codecto.intelligence.finding_validation import FindingValidationEngine
        from codecto.intelligence.reachability import ReachabilityEngine
        from codecto.intelligence.exploitability import ExploitabilityEngine

        logger.info("Running AI Validation Pipeline (Reachability + Exploitability)...")

        if os.getenv("DEEPSEEK_API_KEY"):
            provider = DeepSeekProvider()
        elif os.getenv("GLM_API_KEY"):
            provider = GLMProvider()
        else:
            provider = LocalProvider()

        reachability = ReachabilityEngine(graph)
        exploitability = ExploitabilityEngine(graph)
        validation_engine = FindingValidationEngine(provider, reachability, exploitability)
        return validation_engine.validate_findings(findings)
