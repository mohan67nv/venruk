"""
GA-3A — Reachability Guardrails.

TDD: characterization tests written BEFORE implementation.
Phase 1 (RED): tests proving no limits or observability exist today.
Phase 2 (GREEN): contract tests verifying GA-3A guardrails.

Architecture
------------
GA-3A adds three safety guardrails to ReachabilityAnalyzer without
changing BFS logic, confidence, path IDs, or any other behavior:

  1. max_total_attack_paths  (default 10,000)
  2. max_paths_per_finding   (default 20)
  3. max_entrypoints_bfs     (default 200)

When any limit is hit, a structured warning is emitted and a
``limits_hit`` dict is written to ReachabilityReport.

RED-phase contract (Phase 1)
-----------------------------
  G-R1  No max_total_attack_paths param accepted today.
  G-R2  No max_paths_per_finding param accepted today.
  G-R3  No max_entrypoints_bfs param accepted today.
  G-R4  limits_hit field absent from ReachabilityReport today.

GREEN-phase contract (Phase 2)
--------------------------------
Group G: Guardrail activation.
  G-1   max_total_attack_paths=1: stops after 1 total path.
  G-2   max_total_attack_paths=1: limits_hit flag set.
  G-3   max_paths_per_finding=1: stops after 1 path for a finding.
  G-4   max_paths_per_finding=1: remaining findings still processed.
  G-5   max_entrypoints_bfs=1: only first entrypoint BFS'd.
  G-6   max_entrypoints_bfs=1: entrypoints_skipped recorded.
  G-7   max_entrypoints_bfs=1: limits_hit flag set.

Group O: Observability.
  O-1   limits_hit absent when no limits hit.
  O-2   limits_hit present when max_total_attack_paths hit.
  O-3   limits_hit present when max_paths_per_finding hit.
  O-4   limits_hit present when max_entrypoints_bfs hit.
  O-5   limits_hit contains max_total_attack_paths_hit bool.
  O-6   limits_hit contains max_paths_per_finding_hit bool.
  O-7   limits_hit contains max_entrypoints_bfs_hit bool.
  O-8   limits_hit contains entrypoints_skipped count.

Group NR: Non-regression.
  NR-1  path IDs unchanged by guardrail parameters set to large values.
  NR-2  confidence unchanged by guardrail parameters set to large values.
  NR-3  attack path content unchanged by guardrail parameters.
  NR-4  limits_hit absent when all defaults are far above actual counts.
"""
from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock, patch
import pytest

from venruk.intelligence.callsite import CallSiteReport
from venruk.intelligence.graph import KnowledgeGraph, NodeType, EdgeType
from venruk.intelligence.reachability_models import (
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    ReachabilityReport,
    ReachabilityStatus,
)


# ---------------------------------------------------------------------------
# Minimal graph helpers
# ---------------------------------------------------------------------------

def _make_graph_with_chains(
    ep_names: list[str],
    target_name: str = "vuln_func",
    intermediate: str = "middle",
) -> tuple[KnowledgeGraph, CallSiteReport, list[Entrypoint]]:
    """
    Build a KnowledgeGraph with multiple call chains:
      ep_names[0] → middle → target
      ep_names[1] → middle → target
      ...

    Each entrypoint is an API endpoint.  Returns (graph, csr, entrypoints).
    """
    from venruk.intelligence.graph_schema import CallableKind
    from venruk.intelligence.callsite import CallSite, CallResolutionState

    g = KnowledgeGraph()

    file_id = "file:src/app.py"
    g.add_node(file_id, NodeType.FILE, {"path": "src/app.py"})

    # Add intermediate and target
    mid_id = f"func:src/app.py:{intermediate}"
    tgt_id = f"func:src/app.py:{target_name}"
    g.add_node(mid_id, NodeType.FUNCTION, {
        "name": intermediate, "path": "src/app.py",
        "start_line": 50, "end_line": 55,
    })
    g.add_node(tgt_id, NodeType.FUNCTION, {
        "name": target_name, "path": "src/app.py",
        "start_line": 60, "end_line": 70,
    })
    g.add_edge(mid_id, tgt_id, EdgeType.CALLS)
    g.add_edge(file_id, mid_id, EdgeType.CONTAINS)
    g.add_edge(file_id, tgt_id, EdgeType.CONTAINS)

    entrypoints: list[Entrypoint] = []
    call_sites = []
    resolutions = {}

    for i, ep_name in enumerate(ep_names):
        ep_id = f"func:src/app.py:{ep_name}"
        g.add_node(ep_id, NodeType.API, {
            "name": ep_name, "path": "src/app.py",
            "start_line": i * 10 + 1, "end_line": i * 10 + 5,
            "callable_kind": CallableKind.API_HANDLER,
            "api_method": "GET",
            "api_route": f"/{ep_name}",
        })
        g.add_edge(file_id, ep_id, EdgeType.CONTAINS)
        g.add_edge(ep_id, mid_id, EdgeType.CALLS)

        ep = Entrypoint(
            node_id=ep_id,
            kind=EntrypointKind.API,
            source=EntrypointSource.AST,
            confidence=ReachabilityConfidence.HIGH,
            evidence=f"API handler: {ep_name}",
        )
        entrypoints.append(ep)

        # CallSite: ep_name calls middle
        cs_id = f"cs-{ep_name}-calls-{intermediate}"
        cs = MagicMock()
        cs.id = cs_id
        cs.caller_callable_id = ep_id
        cs.callee_name = intermediate
        cs.file_path = "src/app.py"
        cs.start_line = i * 10 + 3

        res = MagicMock()
        res.state = CallResolutionState.RESOLVED
        res.resolved_callee_id = mid_id
        res.candidate_callee_ids = []

        call_sites.append(cs)
        resolutions[cs_id] = res

    # CallSite: middle calls target
    cs_mid_id = "cs-middle-calls-target"
    cs_mid = MagicMock()
    cs_mid.id = cs_mid_id
    cs_mid.caller_callable_id = mid_id
    cs_mid.callee_name = target_name
    cs_mid.file_path = "src/app.py"
    cs_mid.start_line = 52

    res_mid = MagicMock()
    res_mid.state = CallResolutionState.RESOLVED
    res_mid.resolved_callee_id = tgt_id
    res_mid.candidate_callee_ids = []

    call_sites.append(cs_mid)
    resolutions[cs_mid_id] = res_mid

    csr = MagicMock(spec=CallSiteReport)
    csr.call_sites = call_sites
    csr.resolutions = resolutions

    return g, csr, entrypoints


def _make_finding(fid: str = "finding-1", file_path: str = "src/app.py", line: int = 65):
    """Build a minimal Finding-like mock at a line covered by vuln_func."""
    from venruk.core.models import Finding, Severity, ConfidenceLevel, FindingCategory, Location

    return Finding(
        id=fid,
        title="Test Finding",
        description="test",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line, snippet=""),
        rule_id="SAST-TEST-001",
        scanner="sast",
    )


# ===========================================================================
# Phase 1 — RED: characterization tests proving limits are absent
# ===========================================================================

class TestRedPhaseCharacterization:
    """These tests MUST FAIL before GA-3A is implemented."""

    def test_G_R1_no_max_total_attack_paths_param(self):
        """RED — ReachabilityAnalyzer does not accept max_total_attack_paths."""
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1"])
        # MUST FAIL today — kwarg does not exist
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_total_attack_paths=1,  # type: ignore[call-arg]
        )
        assert analyzer is not None

    def test_G_R2_no_max_paths_per_finding_param(self):
        """RED — ReachabilityAnalyzer does not accept max_paths_per_finding."""
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1"])
        # MUST FAIL today
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_paths_per_finding=5,  # type: ignore[call-arg]
        )
        assert analyzer is not None

    def test_G_R3_no_max_entrypoints_bfs_param(self):
        """RED — ReachabilityAnalyzer does not accept max_entrypoints_bfs."""
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1", "ep2"])
        # MUST FAIL today
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_entrypoints_bfs=1,  # type: ignore[call-arg]
        )
        assert analyzer is not None

    def test_G_R4_limits_hit_absent_from_report(self):
        """RED — ReachabilityReport has no limits_hit field today."""
        from venruk.intelligence.reachability_models import ReachabilityReport

        report = ReachabilityReport()
        # MUST FAIL today — limits_hit does not exist
        assert hasattr(report, "limits_hit"), (
            "RED: limits_hit absent — GA-3A not yet implemented"
        )


# ===========================================================================
# Phase 2 — GREEN: contract tests for GA-3A
# ===========================================================================

class TestMaxTotalAttackPaths:
    """Group G: max_total_attack_paths guardrail."""

    def _run(self, n_eps: int, limit: int, n_findings: int = 1):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(
            [f"ep{i}" for i in range(n_eps)],
        )
        findings = [_make_finding(fid=f"f{i}") for i in range(n_findings)]
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_total_attack_paths=limit,
        )
        return analyzer.analyze_all(findings)

    def test_G1_total_paths_capped(self):
        """With 3 EPs and limit=1, only 1 attack path total is produced."""
        report = self._run(n_eps=3, limit=1)
        assert len(report.attack_paths) <= 1

    def test_G2_limits_hit_flag_set_on_total_cap(self):
        """limits_hit.max_total_attack_paths_hit is True when cap reached."""
        report = self._run(n_eps=3, limit=1)
        assert report.limits_hit is not None
        assert report.limits_hit.get("max_total_attack_paths_hit") is True

    def test_G_total_not_hit_when_under_limit(self):
        """limits_hit.max_total_attack_paths_hit absent or False when under limit."""
        report = self._run(n_eps=1, limit=10000)
        if report.limits_hit:
            assert not report.limits_hit.get("max_total_attack_paths_hit", False)


class TestMaxPathsPerFinding:
    """Group G: max_paths_per_finding guardrail."""

    def _run(self, n_eps: int, limit: int, n_findings: int = 1):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(
            [f"ep{i}" for i in range(n_eps)],
        )
        findings = [_make_finding(fid=f"f{i}") for i in range(n_findings)]
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_paths_per_finding=limit,
        )
        return analyzer.analyze_all(findings)

    def test_G3_per_finding_paths_capped(self):
        """With 5 EPs and per-finding limit=2, finding has ≤2 paths."""
        report = self._run(n_eps=5, limit=2)
        paths_for_f0 = [ap for ap in report.attack_paths if ap.finding_id == "f0"]
        assert len(paths_for_f0) <= 2

    def test_G4_remaining_findings_still_analyzed(self):
        """Per-finding limit on f0 does not prevent analysis of f1."""
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(
            [f"ep{i}" for i in range(3)],
        )
        # two independent findings at the same location
        f0 = _make_finding(fid="f0")
        f1 = _make_finding(fid="f1")
        analyzer = ReachabilityAnalyzer(g, csr, eps, max_paths_per_finding=1)
        report = analyzer.analyze_all([f0, f1])
        # both findings should appear in finding_meta
        assert "f0" in report.finding_meta
        assert "f1" in report.finding_meta

    def test_G_per_finding_limits_hit_flag(self):
        """limits_hit.max_paths_per_finding_hit is True when per-finding cap reached."""
        report = self._run(n_eps=5, limit=1)
        if len([ap for ap in report.attack_paths if ap.finding_id == "f0"]) == 1:
            # Only meaningful if there WERE more paths available
            pass
        # The flag must be set when the limit was actually hit
        # 5 EPs all reaching the same finding with limit=1 should trigger it
        assert report.limits_hit is not None
        assert report.limits_hit.get("max_paths_per_finding_hit") is True


class TestMaxEntrypointsBfs:
    """Group G: max_entrypoints_bfs guardrail."""

    def _run_with_ep_limit(self, n_eps: int, limit: int):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(
            [f"ep{i}" for i in range(n_eps)],
        )
        finding = _make_finding()
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_entrypoints_bfs=limit,
        )
        return analyzer.analyze_all([finding])

    def test_G5_only_first_n_entrypoints_bfsd(self):
        """With 5 EPs and limit=2, at most 2 paths produced (one per BFS'd EP)."""
        report = self._run_with_ep_limit(n_eps=5, limit=2)
        assert len(report.attack_paths) <= 2

    def test_G6_entrypoints_skipped_recorded(self):
        """entrypoints_skipped count reflects truncated EPs."""
        report = self._run_with_ep_limit(n_eps=5, limit=2)
        assert report.limits_hit is not None
        skipped = report.limits_hit.get("entrypoints_skipped", 0)
        assert skipped == 3  # 5 - 2 = 3 skipped

    def test_G7_max_entrypoints_bfs_hit_flag(self):
        """limits_hit.max_entrypoints_bfs_hit is True when limit applied."""
        report = self._run_with_ep_limit(n_eps=5, limit=2)
        assert report.limits_hit is not None
        assert report.limits_hit.get("max_entrypoints_bfs_hit") is True

    def test_G_no_ep_limit_hit_when_under(self):
        """limits_hit flag not set when n_eps <= max_entrypoints_bfs."""
        report = self._run_with_ep_limit(n_eps=2, limit=200)
        if report.limits_hit:
            assert not report.limits_hit.get("max_entrypoints_bfs_hit", False)


class TestObservability:
    """Group O: limits_hit metadata shape and absence rules."""

    def _run_no_limits(self):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1"])
        return ReachabilityAnalyzer(g, csr, eps).analyze_all([_make_finding()])

    def _run_total_limit(self):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1", "ep2", "ep3"])
        return ReachabilityAnalyzer(
            g, csr, eps, max_total_attack_paths=1
        ).analyze_all([_make_finding()])

    def _run_ep_limit(self):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1", "ep2", "ep3"])
        return ReachabilityAnalyzer(
            g, csr, eps, max_entrypoints_bfs=1
        ).analyze_all([_make_finding()])

    def test_O1_limits_hit_absent_or_empty_when_no_limits_triggered(self):
        """No limit triggered → limits_hit is None or empty dict."""
        report = self._run_no_limits()
        assert not report.limits_hit

    def test_O2_limits_hit_present_when_total_cap(self):
        report = self._run_total_limit()
        assert report.limits_hit

    def test_O3_limits_hit_present_when_per_finding_cap(self):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1", "ep2", "ep3"])
        report = ReachabilityAnalyzer(
            g, csr, eps, max_paths_per_finding=1
        ).analyze_all([_make_finding()])
        assert report.limits_hit

    def test_O4_limits_hit_present_when_ep_bfs_cap(self):
        report = self._run_ep_limit()
        assert report.limits_hit

    def test_O5_total_cap_flag_is_bool(self):
        report = self._run_total_limit()
        assert isinstance(report.limits_hit.get("max_total_attack_paths_hit"), bool)

    def test_O6_per_finding_flag_key_present_when_hit(self):
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(["ep1", "ep2", "ep3"])
        report = ReachabilityAnalyzer(
            g, csr, eps, max_paths_per_finding=1
        ).analyze_all([_make_finding()])
        assert "max_paths_per_finding_hit" in (report.limits_hit or {})

    def test_O7_ep_bfs_flag_is_bool(self):
        report = self._run_ep_limit()
        assert isinstance(report.limits_hit.get("max_entrypoints_bfs_hit"), bool)

    def test_O8_entrypoints_skipped_is_int(self):
        report = self._run_ep_limit()
        assert isinstance(report.limits_hit.get("entrypoints_skipped"), int)


class TestNonRegression:
    """Group NR: guardrails must not change path IDs, confidence, or content."""

    def _run_pair(self, n_eps=1):
        """Run analysis with and without guardrails (defaults large)."""
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g, csr, eps = _make_graph_with_chains(
            [f"ep{i}" for i in range(n_eps)],
        )
        finding = _make_finding()

        report_default = ReachabilityAnalyzer(g, csr, eps).analyze_all([finding])
        report_guarded = ReachabilityAnalyzer(
            g, csr, eps,
            max_total_attack_paths=10_000,
            max_paths_per_finding=20,
            max_entrypoints_bfs=200,
        ).analyze_all([finding])
        return report_default, report_guarded

    def test_NR1_path_ids_unchanged(self):
        default, guarded = self._run_pair()
        ids_default = sorted(ap.id for ap in default.attack_paths)
        ids_guarded = sorted(ap.id for ap in guarded.attack_paths)
        assert ids_default == ids_guarded

    def test_NR2_confidence_unchanged(self):
        default, guarded = self._run_pair()
        conf_default = {ap.id: ap.confidence for ap in default.attack_paths}
        conf_guarded = {ap.id: ap.confidence for ap in guarded.attack_paths}
        assert conf_default == conf_guarded

    def test_NR3_path_content_unchanged(self):
        default, guarded = self._run_pair()
        paths_default = {ap.id: ap.path for ap in default.attack_paths}
        paths_guarded = {ap.id: ap.path for ap in guarded.attack_paths}
        assert paths_default == paths_guarded

    def test_NR4_no_limits_hit_when_well_under_thresholds(self):
        _, guarded = self._run_pair()
        assert not guarded.limits_hit
