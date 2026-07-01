"""
RiskStage — canonical home for reachability analysis, attack-path
materialization, and graph-backed risk attribution.

Phase C5: architectural extraction only.
Phase D2: risk attribution added.
P0.1:     sole reachability authority — legacy ScanService block removed.

PipelineContext fields owned
-----------------------------
  entrypoints              — list[Entrypoint] detected by EntrypointDetector
  reachability_report      — ReachabilityReport from ReachabilityAnalyzer
  attack_paths             — list[AttackPath] from AttackPathBuilder (sorted)
  attack_path_summary      — BuildSummary from AttackPathBuilder
  risk_attribution_report  — RiskAttributionReport (Phase D2)

This stage is STRICTLY READ-ONLY with respect to the graph.  It NEVER:
  - adds or removes graph nodes or edges
  - mutates finding severity, metadata, or description
  - changes scoring
  - changes CLI output format
  - re-runs graph parsing

Input prerequisites
-------------------
  context.graph             — fully-built KnowledgeGraph (from GraphStage)
  context.call_site_report  — CallSiteReport (from GraphStage via PythonGraphBuilder)
  context.findings          — correlated findings (from CorrelationStage)

Graceful degradation
--------------------
  - If ``context.graph`` is None, the stage records a warning and returns
    without populating any fields.
  - If no entrypoints are detected, reachability analysis still runs and
    produces UNKNOWN verdicts for all findings; attack_paths will be empty.
  - Any exception during analysis is caught, appended to context.errors,
    and the stage returns without crashing the pipeline.

Pipeline position
-----------------
  Discovery → Scanner → Correlation → Graph → Enrichment → **Risk** → (future: Reporting)
"""

from __future__ import annotations

import time

from venruk.pipeline.context import PipelineContext
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class RiskStage:
    """
    Orchestrates Reachability V2 analysis inside the pipeline.

    Steps:
      1. Detect entrypoints via ``EntrypointDetector``.
      2. Run ``ReachabilityAnalyzer`` against all correlated findings.
      3. Materialize ``AttackPath`` records via ``AttackPathBuilder``.
      4. Store outputs on ``PipelineContext``.

    All components are imported lazily to avoid circular-import issues at
    module load time and to keep the stage testable without the full
    intelligence sub-package in scope.
    """

    name = "risk"

    def run(self, context: PipelineContext) -> PipelineContext:
        stage_start = time.perf_counter()

        if context.graph is None:
            logger.warning("risk_stage_skip_no_graph")
            context.errors.append("RiskStage: skipped — graph not built")
            # P1.4a: record truthful "skipped" status so pipeline does not
            # overwrite it with "success".
            context.stage_diagnostics[self.name] = {
                "duration_ms": round((time.perf_counter() - stage_start) * 1000, 2),
                "status": "skipped",
            }
            return context

        try:
            return self._run_analysis(context)
        except Exception as exc:  # noqa: BLE001
            msg = f"RiskStage: analysis failed — {exc}"
            logger.error("risk_stage_error", error=str(exc), exc_info=True)
            context.errors.append(msg)
            # P1.4a: record truthful "failed" status so pipeline does not
            # overwrite it with "success".
            context.stage_diagnostics[self.name] = {
                "duration_ms": round((time.perf_counter() - stage_start) * 1000, 2),
                "status": "failed",
            }
            return context

    def _run_analysis(self, context: PipelineContext) -> PipelineContext:
        from venruk.intelligence.attack_path_builder import AttackPathBuilder
        from venruk.intelligence.callsite import CallSiteReport
        from venruk.intelligence.entrypoints import EntrypointDetector
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        graph = context.graph
        findings = list(context.findings)
        csr: CallSiteReport = context.call_site_report or CallSiteReport()

        # ── 1. Detect entrypoints ─────────────────────────────────────────────
        entrypoints = EntrypointDetector().detect(graph)
        context.entrypoints = entrypoints
        logger.info(
            "risk_stage_entrypoints",
            count=len(entrypoints),
        )

        # ── 2. Reachability analysis ──────────────────────────────────────────
        reach_cfg = context.config.reachability
        report = ReachabilityAnalyzer(
            graph,
            csr,
            entrypoints,
            max_total_attack_paths=reach_cfg.max_total_attack_paths,
            max_paths_per_finding=reach_cfg.max_paths_per_finding,
            max_entrypoints_bfs=reach_cfg.max_entrypoints_bfs,
        ).analyze_all(findings)
        context.reachability_report = report
        logger.info(
            "risk_stage_reachability",
            findings_analyzed=len(report.finding_meta),
            reachable=len(report.reachable_finding_ids()),
            unknown=len(report.unknown_finding_ids()),
            unreachable=len(report.unreachable_finding_ids()),
            attack_paths_raw=len(report.attack_paths),
        )

        # ── 2a. Write reachability metadata back to each analyzed finding ──────
        # ReachabilityAnalyzer populates report.finding_meta but does not write
        # back to findings — it is the caller's responsibility to do so (P1.1a).
        # We write here, after analyze_all(), so that finding.metadata["reachability"]
        # is available to every downstream consumer (reports, CLI, RiskAttribution,
        # JSON export) without requiring them to hold a reference to the report.
        # finding.severity is NEVER modified; only finding.metadata is touched.
        for finding in findings:
            meta = report.finding_meta.get(finding.id)
            if meta is not None:
                finding.metadata["reachability"] = meta.to_finding_metadata()
        logger.debug(
            "risk_stage_reachability_writeback",
            findings_written=len(report.finding_meta),
        )

        # ── 3. Materialize attack paths ───────────────────────────────────────
        build_result = AttackPathBuilder(graph, report, entrypoints).build()
        context.attack_paths = build_result.attack_paths
        context.attack_path_summary = build_result.summary
        logger.info(
            "risk_stage_attack_paths",
            total_paths=build_result.summary.total_paths,
            reachable_findings=build_result.summary.reachable_findings,
        )

        # ── 4. Graph-backed risk attribution (Phase D2) ───────────────────────
        # EnrichmentStage has already set finding.owner on context.findings.
        # We now build the enriched RiskAttributionReport that consumers
        # (RiskAttributionEngine callers, query helpers, Copilot) can use.
        # NOTE: this covers context.findings only — the ScanService legacy
        # step covers all_findings (including tech-debt findings added later).
        from venruk.intelligence.risk_attribution import RiskAttributionEngine

        attribution_report = RiskAttributionEngine(graph).calculate_risk_report(
            findings=findings,
            reachability_report=report,
            attack_paths=list(build_result.attack_paths),
        )
        context.risk_attribution_report = attribution_report
        logger.info(
            "risk_stage_attribution",
            owners=len(attribution_report.owner_summaries),
            records=len(attribution_report.records),
        )

        return context
