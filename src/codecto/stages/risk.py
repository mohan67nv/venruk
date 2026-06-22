"""
RiskStage — canonical home for reachability analysis, attack-path
materialization, and graph-backed risk attribution.

Phase C5: architectural extraction only.
Phase D2: risk attribution added.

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
  Discovery → Scanner → Correlation → Graph → **Risk** → (future: Reporting)

Backward compatibility
----------------------
The legacy ad-hoc reachability block in ScanService (graph.find_attack_paths)
is preserved unchanged.  The new RiskStage output is additive:
``context.reachability_report``, ``context.attack_paths``, and
``context.attack_path_summary`` are new fields; no existing fields are
modified.
"""

from __future__ import annotations

from codecto.pipeline.context import PipelineContext
from codecto.utils.logger import get_logger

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
        if context.graph is None:
            logger.warning("risk_stage_skip_no_graph")
            context.errors.append("RiskStage: skipped — graph not built")
            return context

        try:
            return self._run_analysis(context)
        except Exception as exc:  # noqa: BLE001
            msg = f"RiskStage: analysis failed — {exc}"
            logger.error("risk_stage_error", error=str(exc), exc_info=True)
            context.errors.append(msg)
            return context

    def _run_analysis(self, context: PipelineContext) -> PipelineContext:
        from codecto.intelligence.attack_path_builder import AttackPathBuilder
        from codecto.intelligence.callsite import CallSiteReport
        from codecto.intelligence.entrypoints import EntrypointDetector
        from codecto.intelligence.reachability_analyzer import ReachabilityAnalyzer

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
        report = ReachabilityAnalyzer(graph, csr, entrypoints).analyze_all(findings)
        context.reachability_report = report
        logger.info(
            "risk_stage_reachability",
            findings_analyzed=len(report.finding_meta),
            reachable=len(report.reachable_finding_ids()),
            unknown=len(report.unknown_finding_ids()),
            unreachable=len(report.unreachable_finding_ids()),
            attack_paths_raw=len(report.attack_paths),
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
        from codecto.intelligence.risk_attribution import RiskAttributionEngine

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
