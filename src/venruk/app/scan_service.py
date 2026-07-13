"""
ScanService — the application-layer entry point for running a full scan.

CLI commands, CI adapters, and (in future) the API server should call
ScanService rather than constructing an Orchestrator directly.

Current pipeline (P0.2):
  DiscoveryStage → ScannerStage → CorrelationStage → GraphStage
    → EnrichmentStage → RiskStage

  1. Builds a PipelineContext from the request parameters.
  2. Runs the ScanPipeline.
  3. Continues with the remaining post-pipeline logic not yet extracted
     to dedicated stages: tech-debt, ownership, risk attribution,
     and scoring.
  4. Exposes last_manifest and last_graph after a scan so that the legacy
     Orchestrator wrapper can maintain backward-compatible attributes.

Pipeline authority (P0.1 / P0.2)
----------------------------------
- RiskStage is the sole reachability and attack-path authority.
  context.entrypoints, context.reachability_report, context.attack_paths,
  and context.attack_path_summary are the canonical outputs.
- ScanService does NOT modify finding.severity or finding.description.
  Scanner-assigned severity is authoritative throughout the pipeline.
- EnrichmentStage owns ownership enrichment (OwnershipEngine +
  OwnershipGraphBuilder).  The inline ownership pass in step 4 handles
  only tech-debt findings appended after the pipeline completes.
- ai_filter parameter is accepted for backward compatibility but is a
  no-op.  The legacy ReachabilityEngine / ExploitabilityEngine /
  FindingValidationEngine AI-filter path was removed in P0.2.

Migration note
--------------
In a future ReportingStage, the tech-debt/ownership/scoring blocks
inside scan() will be extracted and this method will shrink to a thin
pipeline executor.
"""

from __future__ import annotations

import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.core.config import VenrukConfig, load_config
from venruk.core.git import get_repo_name
from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    ScanMode,
    ScanResult,
    Severity,
)
from venruk.pipeline.context import PipelineContext
from venruk.pipeline.pipeline import ScanPipeline
from venruk.plugins.registry import PluginRegistry, get_registry
from venruk.stages.correlation import CorrelationStage
from venruk.stages.discovery import DiscoveryStage
from venruk.stages.enrichment import EnrichmentStage
from venruk.stages.graph import GraphStage
from venruk.stages.risk import RiskStage
from venruk.stages.scanning import ScannerStage
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


def _git_info(root: Path) -> tuple[str | None, str | None]:
    """Best-effort git commit/branch for store manifest (composition layer)."""
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        c = commit.stdout.strip() if commit.returncode == 0 else None
        b = branch.stdout.strip() if branch.returncode == 0 else None
        return c, b
    except Exception:
        return None, None


# ──────────────────────────────────────────────────────────────────────────────
# GA-1 — Attack Path Persistence block (pure function, no I/O)
# ──────────────────────────────────────────────────────────────────────────────


def _extract_node_locations(
    attack_paths: list[Any],
    graph: Any,
) -> dict[str, dict[str, Any]]:
    """
    Build the ``node_locations`` map for GA-1.1.

    Iterates every node ID across all persisted attack paths and queries the
    KnowledgeGraph for ``path``, ``start_line``, and ``end_line`` properties.
    Only nodes that have at least a ``path`` entry in the graph are included;
    nodes absent from the graph or lacking location data are silently skipped.

    Args:
        attack_paths: enriched list of AttackPath objects.
        graph:        KnowledgeGraph (or None when graph is unavailable).

    Returns:
        dict mapping node_id → {file_path, start_line?, end_line?}.
        Always returns a dict (possibly empty); never raises.
    """
    if graph is None:
        return {}

    nx_graph = getattr(graph, "graph", None)
    if nx_graph is None:
        return {}

    seen: set[str] = set()
    locations: dict[str, dict[str, Any]] = {}

    for ap in attack_paths:
        for node_id in getattr(ap, "path", []):
            if node_id in seen:
                continue
            seen.add(node_id)

            node_data: dict[str, Any] = nx_graph.nodes.get(node_id) or {}
            file_path = node_data.get("path")
            if not file_path:
                continue

            entry: dict[str, Any] = {"file_path": file_path}
            start = node_data.get("start_line")
            end = node_data.get("end_line")
            entry["start_line"] = start
            entry["end_line"] = end
            locations[node_id] = entry

    return locations


def _build_attack_path_block(
    reachability_report: Any,
    attack_paths: Any,
    *,
    graph: Any = None,
) -> dict[str, Any] | None:
    """
    Serialize attack-path intelligence into the ``attack_paths.v1`` metadata block.

    Called AFTER RiskStage completes.  Reads context.reachability_report and
    context.attack_paths verbatim — no recomputation, no re-scoring, no BFS.

    Returns None when either argument is None (RiskStage skipped or failed),
    so the caller can guard with ``if block is not None`` before writing the key.

    GA-1.1: accepts an optional ``graph`` keyword argument.  When provided,
    a ``node_locations`` map is added to the block, keyed by node ID and
    containing ``file_path``, ``start_line``, and ``end_line`` sourced
    exclusively from graph node metadata.  When ``graph`` is None the key is
    still present as an empty dict for a consistent schema shape.

    Schema (``attack_paths.v1``)
    ----------------------------
    {
      "schema_version":      "attack_paths.v1",
      "entrypoints":         [ <Entrypoint.to_dict()>, … ],
      "attack_paths":        [ <AttackPath.to_dict()>, … ],
      "finding_meta":        { finding_id: <ReachabilityMeta.to_dict()>, … },
      "stats":               { … }          ← verbatim from ReachabilityReport.stats
      "node_locations":      { node_id: {file_path, start_line, end_line}, … }
      "limits_hit":          { flag: bool, … }   ← GA-3A guardrail flags; {} when clean
      "finding_diagnostics": { finding_id: <FindingDiagnostics.to_dict()>, … }
      "analysis_complete":   bool   ← False when any limits_hit flag was set
    }

    GA-3A observability fields
    --------------------------
    ``limits_hit``          — verbatim from ``ReachabilityReport.limits_hit``.
                              Contains keys set by the analyser when a guardrail
                              fires (e.g. ``max_total_attack_paths_hit: true``).
                              Empty dict ``{}`` when no guardrail triggered.

    ``finding_diagnostics`` — per-finding ``FindingDiagnostics.to_dict()`` for
                              every finding that was analyzed.  Allows downstream
                              consumers to understand why a verdict was reached
                              (e.g. ``depth_limit_hit``, ``hard_gaps_in_scope``).
                              Empty dict when no diagnostics were recorded.

    ``analysis_complete``   — convenience boolean: ``not bool(limits_hit)``.
                              ``False`` means one or more guardrails fired and
                              some entrypoints or paths were silently truncated.
                              CI policy gates SHOULD check this flag before
                              accepting UNREACHABLE verdicts for compliance use.

    Design notes
    ------------
    - ``entrypoints`` is taken from ``reachability_report.entrypoints``, NOT
      from the raw ``context.entrypoints``, to guarantee the block is
      self-contained and consistent with the finding_meta verdicts.
    - ``attack_paths`` uses the enriched list produced by AttackPathBuilder
      (``context.attack_paths``), NOT ``reachability_report.attack_paths``
      (which holds the raw, unenriched paths).  This ensures the persisted
      paths carry the same ``explain`` text and ``unresolved_calls_near_path``
      as the in-memory objects seen by the CLI.
    - ``finding_meta`` uses ``ReachabilityMeta.to_dict()`` which already
      contains the ``finding_id`` field — no redundant nesting.
    - ``stats`` is the report-level aggregate dict (entrypoints, attack_paths,
      findings_analyzed, findings_reachable, findings_unreachable,
      findings_unknown, unresolved_calls).  Consumers that only need counts
      can read stats without deserializing the full path list.

    Backward compatibility
    ----------------------
    Old ScanResult objects that predate GA-1 do not have this key.  Consumers
    should guard with ``metadata.get("attack_paths")``.  A missing block must
    never raise; it simply indicates the data was not persisted in that scan.
    """
    if reachability_report is None or attack_paths is None:
        return None

    report = reachability_report
    paths: list[Any] = attack_paths

    # GA-3A observability: limits_hit is a plain dict (may be empty when no
    # guardrail fired).  finding_diagnostics uses FindingDiagnostics.to_dict()
    # which is already JSON-serialisable.  analysis_complete is derived so that
    # consumers do not need to know which limit keys to inspect.
    limits_hit: dict = dict(getattr(report, "limits_hit", None) or {})
    finding_diagnostics: dict = {
        fid: diag.to_dict()
        for fid, diag in (getattr(report, "finding_diagnostics", None) or {}).items()
    }

    return {
        "schema_version": "attack_paths.v1",
        "entrypoints": [ep.to_dict() for ep in report.entrypoints],
        "attack_paths": [ap.to_dict() for ap in paths],
        "finding_meta": {fid: meta.to_dict() for fid, meta in report.finding_meta.items()},
        "stats": dict(report.stats),
        "node_locations": _extract_node_locations(paths, graph),
        "limits_hit": limits_hit,
        "finding_diagnostics": finding_diagnostics,
        "analysis_complete": not bool(limits_hit),
    }


# ──────────────────────────────────────────────────────────────────────────────
# P1.1b — metadata summary builders (pure functions, no I/O)
# ──────────────────────────────────────────────────────────────────────────────


def _build_reachability_summary(
    reachability_report: Any,
    attack_path_summary: Any,
) -> dict[str, Any] | None:
    """
    Derive the V1 reachability summary dict from the objects that RiskStage
    stored on PipelineContext.

    Returns None when either argument is None (RiskStage was skipped or failed).
    The caller must check for None and omit the key rather than writing None.

    Field mapping
    -------------
    entrypoints_detected    ← len(report.entrypoints)
    findings_analyzed       ← len(report.finding_meta)
    findings_reachable      ← len(report.reachable_finding_ids())
    findings_unreachable    ← len(report.unreachable_finding_ids())
    findings_unknown        ← len(report.unknown_finding_ids())
    attack_paths_total      ← summary.total_paths
    attack_paths_max_length ← summary.max_path_length
    attack_paths_min_length ← summary.min_path_length
    entrypoints_used        ← summary.entrypoints_used
    unresolved_calls        ← len(report.unresolved_calls)
    """
    if reachability_report is None or attack_path_summary is None:
        return None

    report = reachability_report
    summary = attack_path_summary
    return {
        "schema_version": "reachability.v1",
        "entrypoints_detected": len(report.entrypoints),
        "findings_analyzed": len(report.finding_meta),
        "findings_reachable": len(report.reachable_finding_ids()),
        "findings_unreachable": len(report.unreachable_finding_ids()),
        "findings_unknown": len(report.unknown_finding_ids()),
        "attack_paths_total": summary.total_paths,
        "attack_paths_max_length": summary.max_path_length,
        "attack_paths_min_length": summary.min_path_length,
        "entrypoints_used": summary.entrypoints_used,
        "unresolved_calls": len(report.unresolved_calls),
    }


def _build_pipeline_summary(
    stage_diagnostics: Any,
    total_duration_ms: float,
) -> dict[str, Any]:
    """
    Derive the V1 pipeline summary dict from context.stage_diagnostics and
    the total wall-clock duration captured in ScanService.scan().

    stage_diagnostics is a dict[str, {duration_ms, status}] written by
    ScanPipeline.execute() for every stage that ran (success or failure).

    This function is pure — no I/O, testable in isolation.
    """
    stages: dict[str, Any] = {}
    for stage_name, diag in (stage_diagnostics or {}).items():
        stages[stage_name] = {
            "duration_ms": diag.get("duration_ms", 0.0),
            "status": diag.get("status", "unknown"),
        }
    return {
        "schema_version": "pipeline.v1",
        "stages": stages,
        "total_duration_ms": round(total_duration_ms, 2),
    }


def _build_risk_attribution_v2_summary(
    risk_attribution_report: Any,
) -> dict[str, Any] | None:
    """
    Derive the V1 risk_attribution_v2 summary dict from the RiskAttributionReport
    that RiskStage stored on PipelineContext.

    Returns None when the report is None (RiskStage was skipped or failed).
    The caller must check for None and omit the key rather than writing None.

    Scope note
    ----------
    context.risk_attribution_report covers scanner findings only
    (context.findings at the time RiskStage ran).  Tech-debt findings appended
    after the pipeline are NOT included.  This is explicit in findings_scope.

    Exposed per-owner fields (approved V1 whitelist)
    ------------------------------------------------
    reachable_findings      — confirmed reachable from at least one entrypoint
    unreachable_findings    — confirmed unreachable (absence proven)
    unknown_findings        — reachability could not be determined
    not_analyzed_findings   — no reachability report was available
    attack_path_count       — total attack paths leading to this owner's findings
    total_findings          — total findings owned
    risk_score              — cumulative severity-weighted score

    Excluded fields (banned from V1)
    ---------------------------------
    owner_node_id           — graph implementation detail
    evidence                — internal provenance
    blast_radius_services   — already in legacy metadata["risk_attribution"]
    critical/high/medium/low/info breakdown — already in legacy key
    RiskRecord records      — per-finding, already in finding.metadata["reachability"]
    """
    if risk_attribution_report is None:
        return None

    owners: dict[str, Any] = {}
    for owner_name, summary in risk_attribution_report.owner_summaries.items():
        owners[owner_name] = {
            "reachable_findings": summary.reachable_findings,
            "unreachable_findings": summary.unreachable_findings,
            "unknown_findings": summary.unknown_findings,
            "not_analyzed_findings": summary.not_analyzed_findings,
            "attack_path_count": summary.attack_path_count,
            "total_findings": summary.total_findings,
            "risk_score": summary.risk_score,
        }

    return {
        "schema_version": "risk_attribution_v2.v1",
        "findings_scope": "scanner_findings_only",
        "owners": owners,
    }


def _build_ownership_summary(findings: list[Any]) -> dict[str, Any]:
    """
    Derive the V1 ownership summary dict from a list of Finding objects.

    A finding is considered "with owner" when finding.owner is a non-empty,
    non-'Unknown' string.  All other cases (None, empty string, 'Unknown')
    are counted as "without owner".

    This is a pure function — no I/O, no graph access — so it can be tested
    in isolation and called safely after all ownership enrichment is complete.
    """
    with_owner: list[str] = []
    without_count = 0

    for f in findings:
        owner = getattr(f, "owner", None)
        if owner and owner != "Unknown":
            with_owner.append(owner)
        else:
            without_count += 1

    unique_owners = len(set(with_owner))
    return {
        "schema_version": "ownership.v1",
        "unique_owners": unique_owners,
        "findings_with_owner": len(with_owner),
        "findings_without_owner": without_count,
    }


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
        last_context:  The full PipelineContext produced by the last scan.
                       Exposes all stage outputs — attack_paths,
                       reachability_report, entrypoints, ownership_build_result,
                       risk_attribution_report — for callers that need richer
                       data than ScanResult alone provides (e.g. CLI commands).
    """

    def __init__(
        self,
        root_path: Path | None = None,
        config: VenrukConfig | None = None,
        registry: PluginRegistry | None = None,
    ) -> None:
        self.root_path = root_path or Path.cwd()
        self.config = config or load_config(self.root_path)
        self.registry = registry or get_registry()

        # Populated after scan() returns — allows Orchestrator wrapper to keep
        # its backward-compat attributes without re-running discovery.
        self.last_manifest: ProjectManifest | None = None
        self.last_graph = None  # type: ignore[assignment]
        # Full PipelineContext after the last scan().  Exposes all stage outputs
        # (attack_paths, reachability_report, entrypoints, etc.) to callers
        # that need richer data than ScanResult alone provides.
        # None until the first scan() call completes.
        self.last_context: PipelineContext | None = None
        self.last_persisted: bool = False

    def persist_scan(self, result: ScanResult) -> None:
        """Persist scan result to Intelligence Store (single write path — W-E1)."""
        from venruk.store import StoreFactory

        store = StoreFactory.create(self.root_path)
        commit, branch = _git_info(self.root_path)
        store.save_scan(result, git_commit=commit, git_branch=branch)
        try:
            from venruk.store._hot_findings import write_hot_findings_index

            write_hot_findings_index(self.root_path, result)
        except Exception:
            pass
        self.last_persisted = True

    def scan(
        self,
        modules: list[str] | None = None,
        profile: str | None = None,
        scan_mode: ScanMode = ScanMode.QUICK,
        changed_only: bool = False,
        ai_filter: bool = False,
        *,
        persist: bool = False,
        with_runners: list[str] | None = None,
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
            ai_filter:    Accepted for backward compatibility; no-op in P0.2+.
            persist:      When True, save scan to Intelligence Store via persist_scan().
            with_runners: OSS tools to run before native scan (semgrep, trivy, gitleaks).

        Returns:
            ScanResult with findings, scores, and metadata.
        """
        self.last_persisted = False
        # Capture scan start epoch before anything executes.
        scan_started_at = datetime.now(UTC)
        start_time = time.time()  # monotonic reference for duration

        runners = with_runners
        if runners is None and self.config.scan.with_runners:
            runners = list(self.config.scan.with_runners)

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
            oss_runners=runners,
        )

        pipeline = ScanPipeline(
            [
                DiscoveryStage(self.config),
                ScannerStage(self.config),
                CorrelationStage(),
                GraphStage(),
                EnrichmentStage(),
                RiskStage(),
            ]
        )
        context = pipeline.execute(context)

        # Surface pipeline results; expose for backward-compat attributes
        manifest = context.manifest
        self.last_manifest = manifest
        self.last_graph = context.graph
        self.last_context = context
        graph = context.graph

        # Working findings list — starts from the correlated canonical set.
        # Tech-debt, AI validation, and ownership may append or filter.
        all_findings: list[Finding] = list(context.findings)
        # Capture the boundary index before any tech-debt findings are appended.
        # P0.6b: the post-pipeline ownership pass uses this to enrich ONLY the
        # tech-debt delta, not the scanner findings already enriched by
        # EnrichmentStage.
        scanner_findings_count = len(all_findings)

        # Accumulates arbitrary metadata surfaced in the final ScanResult.
        scan_metadata: dict = {}

        # ── 2. Tech Debt Predictor (future: EnrichmentStage) ──────────────────
        from venruk.intelligence.tech_debt import TechDebtPredictor

        logger.info("Running Tech Debt Predictor...")
        td_report = TechDebtPredictor(graph).predict()

        for gc in td_report.god_classes:
            all_findings.append(
                Finding(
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
                    location=Location(file_path=gc["title"], start_line=1, end_line=1, snippet=""),
                    rule_id="ARCH-GOD-CLASS",
                    scanner="tech-debt",
                    cwe_id="",
                    owasp_id="",
                )
            )

        for cp in td_report.chokepoints:
            all_findings.append(
                Finding(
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
                    location=Location(file_path=cp["title"], start_line=1, end_line=1, snippet=""),
                    rule_id="ARCH-CHOKEPOINT",
                    scanner="tech-debt",
                    cwe_id="",
                    owasp_id="",
                )
            )

        # ── 3. Ownership Engine (post-pipeline pass for tech-debt findings) ─────
        # EnrichmentStage already resolved ownership for context.findings.
        # This pass handles ONLY the tech-debt / arch findings appended in
        # step 2 above — the delta since scanner_findings_count.
        # P0.6b: passing all_findings here was a scope bug that re-ran git
        # lookups on already-enriched scanner findings.  The delta slice
        # eliminates that redundant work while preserving identical output.
        tech_debt_findings = all_findings[scanner_findings_count:]
        if tech_debt_findings:
            from venruk.intelligence.ownership import OwnershipEngine

            logger.info(
                "Running Ownership Engine (post-pipeline pass, %d tech-debt findings)...",
                len(tech_debt_findings),
            )
            OwnershipEngine(str(self.root_path)).enrich_findings(tech_debt_findings, graph=None)
        else:
            logger.debug("Ownership Engine post-pipeline pass skipped — no tech-debt findings.")

        # ── 4. Risk Attribution ───────────────────────────────────────────────
        # context.risk_attribution_report (Phase D2) contains the enriched
        # RiskAttributionReport covering context.findings + reachability.
        # The legacy call below is kept for all_findings (which includes
        # tech-debt findings appended in step 2 above).  ScanResult consumers
        # that read scan_metadata["risk_attribution"] continue to receive the
        # exact same dict structure — backward compatibility is guaranteed.
        from venruk.intelligence.risk_attribution import RiskAttributionEngine

        logger.info("Running Risk Attribution Engine...")
        risk_attribution = RiskAttributionEngine(graph).calculate_risk(all_findings)
        scan_metadata["risk_attribution"] = risk_attribution

        # ── 5. Intelligence summaries (P1.1b) ────────────────────────────────
        # Derive lightweight summary dicts from the PipelineContext outputs
        # produced by RiskStage and EnrichmentStage.  These are additive: they
        # do NOT replace or modify any existing metadata key.
        reachability_summary = _build_reachability_summary(
            context.reachability_report,
            context.attack_path_summary,
        )
        if reachability_summary is not None:
            scan_metadata["reachability"] = reachability_summary

        scan_metadata["ownership"] = _build_ownership_summary(all_findings)

        # ── P1.1c: D2 Risk Attribution V2 summary ────────────────────────────
        # context.risk_attribution_report is the RiskAttributionReport produced
        # by RiskStage (Phase D2), covering scanner findings only.
        # We project only the approved V1 whitelist; graph internals are hidden.
        # The key is omitted entirely when the report is None.
        risk_v2_summary = _build_risk_attribution_v2_summary(
            context.risk_attribution_report,
        )
        if risk_v2_summary is not None:
            scan_metadata["risk_attribution_v2"] = risk_v2_summary

        # ── GA-1: Attack path persistence ─────────────────────────────────────
        # Serialize context.attack_paths (enriched, from AttackPathBuilder) and
        # context.reachability_report into the attack_paths.v1 block.
        # No recomputation — verbatim serialization of what RiskStage produced.
        # The key is omitted entirely when reachability_report or attack_paths
        # is None (i.e., RiskStage was skipped or failed).
        attack_path_block = _build_attack_path_block(
            context.reachability_report,
            context.attack_paths,
            graph=context.graph,
        )
        if attack_path_block is not None:
            scan_metadata["attack_paths"] = attack_path_block

        # ── P1.4: Pipeline observability ─────────────────────────────────────
        # context.stage_diagnostics is populated by ScanPipeline.execute() with
        # per-stage {duration_ms, status}.  total_duration_ms is derived from
        # context.timings["_pipeline_total"] (seconds → ms).
        pipeline_total_ms = context.timings.get("_pipeline_total", 0.0) * 1000
        scan_metadata["pipeline"] = _build_pipeline_summary(
            context.stage_diagnostics,
            pipeline_total_ms,
        )

        from venruk.core.git import get_current_commit

        scan_metadata["incremental"] = {
            "git_commit": get_current_commit(self.root_path),
            "changed_files": len(context.changed_files or []),
            "cached_findings": len(context.cached_findings),
            "files_to_scan": len(context.manifest.source_files) if context.manifest else 0,
            "parallel_workers": self.config.scan.parallel_workers,
            "mode": context.scan_mode.value,
        }

        # ── 6. Graph telemetry ────────────────────────────────────────────────
        # Reachability, attack paths, and risk attribution are produced by
        # RiskStage (Phase C5/D2) and stored on PipelineContext.  No severity
        # or description mutation occurs here.
        logger.info(
            "knowledge_graph_complete",
            nodes=graph.graph.number_of_nodes(),
            edges=graph.graph.number_of_edges(),
            attack_paths=len(context.attack_paths or []),
        )

        # ── 7. Scoring + final ScanResult (future: ReportingStage) ───────────
        from venruk.scoring.engine import calculate_scores

        scores = calculate_scores(all_findings)
        duration = time.time() - start_time

        # Capture scan completion epoch immediately after scoring finishes.
        # Both lifecycle fields are set explicitly — no throwaway ScanResult().
        scan_completed_at = datetime.now(UTC)

        result = ScanResult(
            project_name=get_repo_name(self.root_path) or self.root_path.name,
            scan_started_at=scan_started_at,
            scan_completed_at=scan_completed_at,
            timestamp=scan_completed_at,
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

        if persist:
            previous_count: int | None = None
            try:
                from venruk.intelligence.context import IntelligenceContextProvider
                from venruk.store import StoreFactory

                store = StoreFactory.resolve(self.root_path)
                load = IntelligenceContextProvider(store).load_latest()
                if load.ok and load.context is not None and load.context.scan_result:
                    previous_count = len(load.context.scan_result.findings)
            except Exception:
                previous_count = None
            self.persist_scan(result)
        else:
            previous_count = None

        from venruk.platform.observability import (
            record_scan_pipeline_duration,
            record_scan_quality_gauges,
        )

        record_scan_pipeline_duration(duration * 1000, lines_scanned=result.lines_scanned or 0)
        record_scan_quality_gauges(
            success=True,
            finding_count=len(all_findings),
            previous_finding_count=previous_count,
            files_scanned=len(context.original_source_files),
            lines_scanned=result.lines_scanned or 0,
        )

        return result

    def scan_incremental(self, *, persist: bool = False, **kwargs: Any) -> ScanResult:
        """Git-aware incremental scan — changed files + content cache (P6-2 / ADR-017)."""
        return self.scan(
            scan_mode=ScanMode.CHANGED,
            changed_only=True,
            persist=persist,
            **kwargs,
        )
