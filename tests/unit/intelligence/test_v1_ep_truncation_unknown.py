"""
V1 Fix: F-RC1-2 — Entrypoint Truncation must produce UNKNOWN, not UNREACHABLE.

Context
-------
GA-3A truncates entrypoints to ``max_entrypoints_bfs`` at construction time.
The BFS cache is only built for the stored entrypoints.

When a finding is reachable *only* from a dropped entrypoint:
- ``best_path_info`` remains None after the loop.
- The verdict matrix fires.
- On a gap-free graph (zero hard/soft gaps, no depth limit, all_visited non-empty),
  the matrix emits ``UNREACHABLE / HIGH`` — a false negative.

This is wrong because absence cannot be proven when entrypoints were dropped.

Fix: add a guard before the verdict matrix in ``_analyze_internal``:
    if self._entrypoints_skipped > 0:
        return UNKNOWN / LOW

RED-phase contract (prove the false UNREACHABLE today on gap-free graphs)
--------------------------------------------------------------------------
  EP-R1  On a gap-free graph with 3 EPs, max_entrypoints_bfs=2 drops EP #3.
         A finding reachable ONLY from EP #3 returns UNREACHABLE/HIGH today.
         (Must fail after the fix is applied → this assertion flips.)

  EP-R2  Same scenario: the returned status is NOT UNKNOWN today.

  EP-R3  Same scenario: limits_hit contains max_entrypoints_bfs_hit after
         analyze_all(), confirming truncation happened.

GREEN-phase contract (after fix is applied)
-------------------------------------------
Group EP-G (correct UNKNOWN on truncated EP sets):
  EP-G1  Finding reachable only from dropped EP → UNKNOWN / LOW (not UNREACHABLE).
  EP-G2  Finding reachable from a kept EP → still REACHABLE (fix is not over-broad).
  EP-G3  Finding unreachable from ALL kept EPs on a gap-free graph WITH no dropped
         EPs → still UNREACHABLE/HIGH (no regression on non-truncated case).
  EP-G4  When max_entrypoints_bfs >= len(entrypoints), _entrypoints_skipped == 0
         and a gap-free UNREACHABLE is still emitted correctly.
  EP-G5  analyze_all() limits_hit["max_entrypoints_bfs_hit"] is set when EPs were
         dropped.

Group EP-NR (non-regression):
  EP-NR1  REACHABLE verdict unchanged when target is reachable from a kept EP.
  EP-NR2  UNKNOWN verdict from hard-gaps is not affected by the fix.
  EP-NR3  AttackPath IDs unchanged.
  EP-NR4  analyze() and analyze_all() return consistent status for the same finding.
"""
from __future__ import annotations

import pytest

from venruk.intelligence.callsite import CallResolutionState, CallSiteReport
from venruk.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer
from venruk.intelligence.reachability_models import (
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    ReachabilityStatus,
)


# ---------------------------------------------------------------------------
# Minimal graph/CSR helpers (same pattern as test_f_conf_order.py)
# ---------------------------------------------------------------------------

def _add_node(
    g: KnowledgeGraph,
    nid: str,
    path: str,
    name: str,
    start: int = 1,
    end: int = 10,
) -> None:
    g.graph.add_node(
        nid,
        type=NodeType.FUNCTION,
        path=path,
        name=name,
        start_line=start,
        end_line=end,
        aliases=[nid],
    )


def _add_call(g: KnowledgeGraph, src: str, dst: str) -> None:
    g.graph.add_edge(src, dst, type=EdgeType.CALLS)


def _ep(node_id: str, kind: EntrypointKind = EntrypointKind.API,
        conf: ReachabilityConfidence = ReachabilityConfidence.HIGH) -> Entrypoint:
    return Entrypoint(
        node_id=node_id,
        kind=kind,
        confidence=conf,
        source=EntrypointSource.FRAMEWORK,
        evidence=f"ep:{node_id}",
    )


def _empty_csr() -> CallSiteReport:
    from venruk.intelligence.callsite import CallSiteReport as CSR
    return CSR(call_sites=[], resolutions={})


def _make_finding(file_path: str, line: int = 5):
    from unittest.mock import MagicMock
    f = MagicMock()
    f.id = f"finding:{file_path}:{line}"
    f.location = MagicMock()
    f.location.file_path = file_path
    f.location.start_line = line
    f.metadata = {}
    return f


# ---------------------------------------------------------------------------
# Minimal gap-free 3-EP graph fixture
#
# ep1_node  ──calls──> vuln_fn   (EP #1 kept by max_entrypoints_bfs=2)
# ep2_node             (no path to vuln_fn; EP #2 kept)
# ep3_node  ──calls──> vuln_fn   (EP #3 dropped when max_entrypoints_bfs=2)
# vuln_fn   ← finding location
# ---------------------------------------------------------------------------

VULN_FILE = "app/vuln.py"
VULN_NODE = f"func:{VULN_FILE}:vuln_fn"
EP1_NODE  = "func:app/ep1.py:handler_a"
EP2_NODE  = "func:app/ep2.py:handler_b"
EP3_NODE  = "func:app/ep3.py:handler_c"


@pytest.fixture()
def gap_free_graph():
    g = KnowledgeGraph()
    _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
    _add_node(g, EP2_NODE,  "app/ep2.py",  "handler_b", 1, 20)
    _add_node(g, EP3_NODE,  "app/ep3.py",  "handler_c", 1, 20)
    _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
    # EP1 can reach the finding; EP3 can reach it too; EP2 cannot
    _add_call(g, EP1_NODE, VULN_NODE)
    _add_call(g, EP3_NODE, VULN_NODE)
    return g


@pytest.fixture()
def vuln_finding():
    return _make_finding(VULN_FILE, line=5)


# ---------------------------------------------------------------------------
# RED-phase tests — these PASS before the fix (they characterise the bug).
# They will FAIL after the fix is applied.
# ---------------------------------------------------------------------------

class TestEPTruncationRED:
    """
    RED tests: document the pre-fix behaviour.

    EP-R1 and EP-R2 are marked xfail because the fix has been applied —
    the buggy UNREACHABLE verdict no longer occurs.
    EP-R3 passes both before and after the fix (limits_hit is always set).
    """

    @pytest.mark.xfail(
        reason="F-RC1-2 fix applied: UNREACHABLE is no longer returned when EPs skipped",
        strict=True,
    )
    def test_EP_R1_dropped_ep_finding_returns_unreachable_today(
        self, gap_free_graph, vuln_finding
    ):
        """
        EP-R1 (xfail): previously returned UNREACHABLE when only dropped EP reached finding.
        After fix: returns UNKNOWN.
        """
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, EP2_NODE,  "app/ep2.py",  "handler_b", 1, 20)
        _add_node(g, EP3_NODE,  "app/ep3.py",  "handler_c", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        _add_call(g, EP3_NODE, VULN_NODE)

        csr = _empty_csr()
        eps = [_ep(EP1_NODE), _ep(EP2_NODE), _ep(EP3_NODE)]
        analyzer = ReachabilityAnalyzer(g, csr, eps, max_entrypoints_bfs=2)
        meta = analyzer.analyze(vuln_finding)
        # This assertion fails after the fix (correctly returns UNKNOWN now)
        assert meta.status == ReachabilityStatus.UNREACHABLE

    @pytest.mark.xfail(
        reason="F-RC1-2 fix applied: verdict is now UNKNOWN (fix is in place)",
        strict=True,
    )
    def test_EP_R2_dropped_ep_finding_not_unknown_today(
        self, gap_free_graph, vuln_finding
    ):
        """EP-R2 (xfail): previously the verdict was NOT UNKNOWN; after fix it is."""
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, EP2_NODE,  "app/ep2.py",  "handler_b", 1, 20)
        _add_node(g, EP3_NODE,  "app/ep3.py",  "handler_c", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        _add_call(g, EP3_NODE, VULN_NODE)

        csr = _empty_csr()
        eps = [_ep(EP1_NODE), _ep(EP2_NODE), _ep(EP3_NODE)]
        analyzer = ReachabilityAnalyzer(g, csr, eps, max_entrypoints_bfs=2)
        meta = analyzer.analyze(vuln_finding)
        # This assertion fails after fix (status is now UNKNOWN)
        assert meta.status != ReachabilityStatus.UNKNOWN

    def test_EP_R3_limits_hit_recorded_after_analyze_all(
        self, gap_free_graph, vuln_finding
    ):
        """EP-R3: limits_hit contains max_entrypoints_bfs_hit after analyze_all()."""
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, EP2_NODE,  "app/ep2.py",  "handler_b", 1, 20)
        _add_node(g, EP3_NODE,  "app/ep3.py",  "handler_c", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        _add_call(g, EP3_NODE, VULN_NODE)

        csr = _empty_csr()
        eps = [_ep(EP1_NODE), _ep(EP2_NODE), _ep(EP3_NODE)]
        analyzer = ReachabilityAnalyzer(g, csr, eps, max_entrypoints_bfs=2)
        report = analyzer.analyze_all([vuln_finding])
        assert "max_entrypoints_bfs_hit" in report.limits_hit, (
            "limits_hit should record entrypoint truncation"
        )


# ---------------------------------------------------------------------------
# GREEN-phase tests — these must PASS after the fix is applied.
# ---------------------------------------------------------------------------

class TestEPTruncationGREEN:
    """GREEN tests: correct UNKNOWN behaviour after the fix."""

    def _truncated_analyzer(self, only_ep3_reaches: bool = True):
        """
        Build a gap-free graph with 3 EPs where max_entrypoints_bfs=2 drops EP3.
        ``only_ep3_reaches``: if True, only EP3 reaches VULN_NODE.
                              if False, EP1 also reaches VULN_NODE.
        """
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, EP2_NODE,  "app/ep2.py",  "handler_b", 1, 20)
        _add_node(g, EP3_NODE,  "app/ep3.py",  "handler_c", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        _add_call(g, EP3_NODE, VULN_NODE)
        if not only_ep3_reaches:
            _add_call(g, EP1_NODE, VULN_NODE)

        csr = _empty_csr()
        eps = [_ep(EP1_NODE), _ep(EP2_NODE), _ep(EP3_NODE)]
        return ReachabilityAnalyzer(
            g, csr, eps,
            max_entrypoints_bfs=2,
        )

    def test_EP_G1_dropped_ep_only_finding_returns_unknown(self, vuln_finding):
        """EP-G1: Finding reachable ONLY from dropped EP → UNKNOWN/LOW."""
        analyzer = self._truncated_analyzer(only_ep3_reaches=True)
        meta = analyzer.analyze(vuln_finding)
        assert meta.status == ReachabilityStatus.UNKNOWN, (
            f"Expected UNKNOWN but got {meta.status}"
        )
        assert meta.confidence == ReachabilityConfidence.LOW, (
            f"Expected LOW confidence but got {meta.confidence}"
        )

    def test_EP_G2_reachable_from_kept_ep_is_still_reachable(self, vuln_finding):
        """EP-G2: Finding reachable from a KEPT EP is still REACHABLE."""
        analyzer = self._truncated_analyzer(only_ep3_reaches=False)
        meta = analyzer.analyze(vuln_finding)
        assert meta.status == ReachabilityStatus.REACHABLE, (
            f"Expected REACHABLE but got {meta.status}"
        )

    def test_EP_G3_no_truncation_gap_free_unreachable_unchanged(self, vuln_finding):
        """EP-G3: No truncation + gap-free + finding truly unreachable → UNREACHABLE/HIGH."""
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        # EP1 does NOT call vuln_fn; no truncation

        csr = _empty_csr()
        eps = [_ep(EP1_NODE)]
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_entrypoints_bfs=200,  # no truncation
        )
        meta = analyzer.analyze(vuln_finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE, (
            f"Non-truncated gap-free case must remain UNREACHABLE, got {meta.status}"
        )
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_EP_G4_sufficient_bfs_limit_no_truncation(self, vuln_finding):
        """EP-G4: max_entrypoints_bfs >= len(entrypoints) → _entrypoints_skipped==0."""
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)

        csr = _empty_csr()
        eps = [_ep(EP1_NODE)]
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_entrypoints_bfs=5,  # more than available — no skip
        )
        assert analyzer._entrypoints_skipped == 0

    def test_EP_G5_limits_hit_set_in_analyze_all(self, vuln_finding):
        """EP-G5: limits_hit["max_entrypoints_bfs_hit"] is set when EPs were dropped."""
        analyzer = self._truncated_analyzer(only_ep3_reaches=True)
        report = analyzer.analyze_all([vuln_finding])
        assert report.limits_hit.get("max_entrypoints_bfs_hit") is True

    def test_EP_NR1_reachable_verdict_unchanged(self, vuln_finding):
        """EP-NR1: REACHABLE verdict is unchanged when target is reachable from kept EP."""
        analyzer = self._truncated_analyzer(only_ep3_reaches=False)
        meta_single = analyzer.analyze(vuln_finding)
        report = analyzer.analyze_all([vuln_finding])
        assert meta_single.status == ReachabilityStatus.REACHABLE
        assert report.finding_meta[vuln_finding.id].status == ReachabilityStatus.REACHABLE

    def test_EP_NR2_hard_gap_unknown_unaffected(self, vuln_finding):
        """EP-NR2: UNKNOWN from hard-gaps is not degraded by the fix."""
        from venruk.intelligence.callsite import CallSite, CallResolution

        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, "func:app/mid.py:mid",  "app/mid.py",  "mid",  1, 10)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        _add_call(g, EP1_NODE, "func:app/mid.py:mid")

        # Add a hard gap (UNRESOLVED call site) from EP1
        cs = CallSite(
            id="cs1",
            caller_callable_id=EP1_NODE,
            callee_name="external_fn",
            callee_expression="external_fn()",
            file_path="app/ep1.py",
            start_line=5,
            start_col=4,
            end_line=5,
            end_col=20,
        )
        res = CallResolution(state=CallResolutionState.UNRESOLVED)
        csr = CallSiteReport(call_sites=[cs], resolutions={"cs1": res})

        eps = [_ep(EP1_NODE)]
        analyzer = ReachabilityAnalyzer(
            g, csr, eps,
            max_entrypoints_bfs=200,  # no truncation
        )
        meta = analyzer.analyze(vuln_finding)
        # Hard gap → UNKNOWN regardless of fix
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_EP_NR3_attack_path_ids_unchanged(self, vuln_finding):
        """EP-NR3: AttackPath IDs are not changed by the fix (hash of path content)."""
        analyzer = self._truncated_analyzer(only_ep3_reaches=False)
        report1 = analyzer.analyze_all([vuln_finding])

        # Build a fresh analyzer with same config
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, EP2_NODE,  "app/ep2.py",  "handler_b", 1, 20)
        _add_node(g, EP3_NODE,  "app/ep3.py",  "handler_c", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        _add_call(g, EP3_NODE, VULN_NODE)
        _add_call(g, EP1_NODE, VULN_NODE)
        csr = _empty_csr()
        eps = [_ep(EP1_NODE), _ep(EP2_NODE), _ep(EP3_NODE)]
        analyzer2 = ReachabilityAnalyzer(
            g, csr, eps,
            max_entrypoints_bfs=2,
        )
        report2 = analyzer2.analyze_all([vuln_finding])

        ids1 = {ap.id for ap in report1.attack_paths}
        ids2 = {ap.id for ap in report2.attack_paths}
        assert ids1 == ids2, "Attack path IDs must be deterministic across analyzer instances"

    def test_EP_NR4_analyze_and_analyze_all_consistent(self, vuln_finding):
        """EP-NR4: analyze() and analyze_all() return the same status."""
        analyzer = self._truncated_analyzer(only_ep3_reaches=True)
        meta_single = analyzer.analyze(vuln_finding)

        # Fresh analyzer for analyze_all (indexes are lazy but stateful)
        g = KnowledgeGraph()
        _add_node(g, EP1_NODE,  "app/ep1.py",  "handler_a", 1, 20)
        _add_node(g, EP2_NODE,  "app/ep2.py",  "handler_b", 1, 20)
        _add_node(g, EP3_NODE,  "app/ep3.py",  "handler_c", 1, 20)
        _add_node(g, VULN_NODE, VULN_FILE,     "vuln_fn",   1, 10)
        _add_call(g, EP3_NODE, VULN_NODE)
        csr = _empty_csr()
        eps = [_ep(EP1_NODE), _ep(EP2_NODE), _ep(EP3_NODE)]
        analyzer2 = ReachabilityAnalyzer(g, csr, eps, max_entrypoints_bfs=2)
        report = analyzer2.analyze_all([vuln_finding])

        assert meta_single.status == report.finding_meta[vuln_finding.id].status
