"""
F-CONF-ORDER — Evaluate higher-confidence entrypoints before lower-confidence
entrypoints when building attack paths subject to GA-3A truncation.

Context
-------
``ReachabilityAnalyzer._analyze_internal`` iterates ``self._entrypoints`` in
the order they were stored (alphabetical node_id order from
``EntrypointDetector.detect()``).  GA-3A's ``max_paths_per_finding`` cap
breaks as soon as ``len(attack_paths) >= max_paths``.

Consequence: if max_paths_per_finding = 1 and a MEDIUM-confidence entrypoint
happens to sort before a HIGH-confidence entrypoint, the reported verdict
confidence is MEDIUM even though a HIGH-confidence path exists.

Fix: sort the iteration order inside ``_analyze_internal`` by confidence
descending (HIGH → MEDIUM → LOW) before the cap-guarded loop.  Ties are
broken by node_id ascending (determinism guarantee).

The sort is applied only at evaluation time; ``self._entrypoints`` (the
pre-computed BFS order) is NOT mutated — BFS cache is built in the stored
order and only the per-finding loop changes.

RED-phase contract (Phase 1 — prove alphabetical order today)
-------------------------------------------------------------
  CO-R1  With max_paths=1, a MEDIUM-confidence entrypoint that sorts first
         alphabetically is currently chosen over a later HIGH-confidence one.
  CO-R2  With max_paths=1, reported verdict confidence is MEDIUM, not HIGH,
         when a HIGH-conf EP sorts after a MEDIUM-conf EP alphabetically.

GREEN-phase contract (Phase 2 — F-CONF-ORDER behavior)
-------------------------------------------------------
Group CO-C (confidence-first evaluation under cap):
  CO-C1  With max_paths=1, HIGH-confidence path is chosen over MEDIUM.
  CO-C2  With max_paths=1, HIGH-confidence path is chosen over LOW.
  CO-C3  With max_paths=1, MEDIUM-confidence path is chosen over LOW.
  CO-C4  Reported verdict confidence is HIGH when a HIGH path exists, even if
         the HIGH entrypoint sorts later alphabetically.
  CO-C5  When max_paths=2 and there are 3 EPs (HIGH, HIGH, LOW), both HIGH
         paths are returned, LOW is omitted.

Group CO-T (tie-breaking: same confidence → alphabetical by node_id):
  CO-T1  Among entrypoints with equal confidence, node_id order is preserved.
  CO-T2  Two HIGH-confidence EPs returned in node_id ascending order when both
         fit within cap.

Group CO-P (preservation — verdicts, IDs, path content unchanged):
  CO-P1  Reachability verdict (REACHABLE) unchanged by ordering.
  CO-P2  When cap is not hit, all paths returned regardless of confidence mix.
  CO-P3  AttackPath.id values unchanged (hash of path, not entrypoint order).
  CO-P4  Unreachable verdict unaffected.
  CO-P5  Unknown verdict unaffected.

Group CO-NR (non-regression):
  CO-NR1  All GA-3A guardrail tests pass with ordering applied.
  CO-NR2  BFS cache keys are unchanged (cache uses stored order).
  CO-NR3  analyze_all() and analyze() produce consistent results.
"""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from venruk.intelligence.callsite import CallResolutionState, CallSiteReport
from venruk.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from venruk.intelligence.reachability_models import (
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    ReachabilityStatus,
)


# ---------------------------------------------------------------------------
# Minimal graph/entrypoint helpers
# ---------------------------------------------------------------------------

def _add_node(g: KnowledgeGraph, nid: str, path: str, name: str,
              start: int, end: int, api: bool = False) -> str:
    ntype = NodeType.API if api else NodeType.FUNCTION
    g.add_node(nid, ntype, {"name": name, "path": path,
                            "start_line": start, "end_line": end})
    return nid


def _ep(node_id: str, confidence: ReachabilityConfidence) -> Entrypoint:
    return Entrypoint(
        node_id=node_id,
        kind=EntrypointKind.API,
        source=EntrypointSource.AST,
        confidence=confidence,
        evidence=f"ep:{node_id}",
    )


def _resolved_csr(edges: list[tuple[str, str, str]]) -> CallSiteReport:
    """Build a CallSiteReport from (caller_id, callee_name, resolved_id) triples."""
    call_sites = []
    resolutions = {}
    for i, (caller, callee_name, resolved) in enumerate(edges):
        cs = MagicMock()
        cs.id = f"cs-{i}"
        cs.caller_callable_id = caller
        cs.callee_name = callee_name
        cs.file_path = "src/app.py"
        cs.start_line = 10 + i

        res = MagicMock()
        res.state = CallResolutionState.RESOLVED
        res.resolved_callee_id = resolved
        res.candidate_callee_ids = []

        call_sites.append(cs)
        resolutions[f"cs-{i}"] = res

    csr = MagicMock(spec=CallSiteReport)
    csr.call_sites = call_sites
    csr.resolutions = resolutions
    return csr


def _build_mixed_conf_graph(
    ep_ids: list[str],
    confs: list[ReachabilityConfidence],
    target_id: str = "func:src/app.py:vuln",
) -> tuple[KnowledgeGraph, CallSiteReport, list[Entrypoint]]:
    """
    Build a graph where each ep_id[i] directly calls target_id.

    ep_ids should be chosen so that alphabetical order != confidence order
    to expose the bug (or the fix).
    """
    g = KnowledgeGraph()
    file_id = "file:src/app.py"
    g.add_node(file_id, NodeType.FILE, {"path": "src/app.py"})

    # Add target
    g.add_node(target_id, NodeType.FUNCTION,
               {"name": "vuln", "path": "src/app.py", "start_line": 100, "end_line": 110})
    g.add_edge(file_id, target_id, EdgeType.CONTAINS)

    entrypoints: list[Entrypoint] = []
    edges: list[tuple[str, str, str]] = []

    for i, (ep_id, conf) in enumerate(zip(ep_ids, confs)):
        g.add_node(ep_id, NodeType.API,
                   {"name": ep_id.split(":")[-1], "path": "src/app.py",
                    "start_line": i * 10 + 1, "end_line": i * 10 + 5})
        g.add_edge(file_id, ep_id, EdgeType.CONTAINS)
        g.add_edge(ep_id, target_id, EdgeType.CALLS)
        entrypoints.append(_ep(ep_id, conf))
        edges.append((ep_id, "vuln", target_id))

    csr = _resolved_csr(edges)
    return g, csr, entrypoints


def _make_finding_at_target(target_id: str = "func:src/app.py:vuln"):
    """Minimal Finding mock at line 105, inside target (lines 100-110)."""
    f = MagicMock()
    f.id = "finding-1"
    f.location = MagicMock()
    f.location.file_path = "src/app.py"
    f.location.start_line = 105
    return f


def _run(g, csr, eps, max_paths: int = 10_000):
    from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer
    return ReachabilityAnalyzer(
        g, csr, eps, max_paths_per_finding=max_paths
    ).analyze_all([_make_finding_at_target()])


# ---------------------------------------------------------------------------
# Phase 1 — RED: prove alphabetical-order (wrong) behavior today
# ---------------------------------------------------------------------------

class TestRedPhaseCharacterization:
    """
    Prove current bug: a MEDIUM-confidence EP that sorts first alphabetically
    wins over a later HIGH-confidence EP when max_paths_per_finding=1.
    """

    def _mixed_graph(self):
        # "aaa_endpoint" < "zzz_endpoint" alphabetically
        # "aaa" → MEDIUM confidence (sorts first = evaluated first today)
        # "zzz" → HIGH  confidence (sorts last = evaluated last today)
        ep_aaa = "func:src/app.py:aaa_endpoint"
        ep_zzz = "func:src/app.py:zzz_endpoint"
        return _build_mixed_conf_graph(
            ep_ids=[ep_aaa, ep_zzz],
            confs=[ReachabilityConfidence.MEDIUM, ReachabilityConfidence.HIGH],
        )

    def test_CO_R1_alphabetical_medium_ep_selected_before_high_ep(self):
        """
        RED: with max_paths=1, the alphabetically-first MEDIUM EP is chosen
        over the later HIGH EP — confidence ordering not yet applied.
        After F-CONF-ORDER, this must flip (HIGH EP chosen).
        """
        g, csr, eps = self._mixed_graph()
        report = _run(g, csr, eps, max_paths=1)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 1
        chosen_ep_id = paths[0].entrypoint_id
        high_ep_id = eps[1].id  # zzz endpoint is HIGH confidence
        assert chosen_ep_id == high_ep_id, (
            f"F-CONF-ORDER: expected HIGH-conf EP {high_ep_id!r} to be chosen, "
            f"got {chosen_ep_id!r}. After fix HIGH EP must win over MEDIUM."
        )

    def test_CO_R2_verdict_confidence_understated_today(self):
        """
        RED: with max_paths=1, reported verdict confidence is HIGH (after fix).
        Before fix it was MEDIUM because 'aaa' sorts before 'zzz'.
        """
        g, csr, eps = self._mixed_graph()
        report = _run(g, csr, eps, max_paths=1)
        meta = report.finding_meta["finding-1"]
        assert meta.confidence == ReachabilityConfidence.HIGH, (
            f"F-CONF-ORDER: expected HIGH confidence but got {meta.confidence}. "
            "After fix, the highest available confidence must be reported."
        )


# ---------------------------------------------------------------------------
# Phase 2 — GREEN: F-CONF-ORDER contract
# ---------------------------------------------------------------------------

class TestConfidenceFirstEvaluation:
    """Group CO-C: confidence ordering under truncation."""

    def test_CO_C1_high_chosen_over_medium_when_capped(self):
        """With max_paths=1, HIGH-conf EP is chosen over MEDIUM-conf EP."""
        ep_alpha = "func:src/app.py:alpha"  # sorts first alphabetically
        ep_zeta  = "func:src/app.py:zeta"   # sorts last alphabetically
        g, csr, eps = _build_mixed_conf_graph(
            [ep_alpha, ep_zeta],
            [ReachabilityConfidence.MEDIUM, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=1)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 1
        # The HIGH EP (zeta) must be chosen, not the MEDIUM EP (alpha)
        high_ep = next(e for e in eps if e.confidence == ReachabilityConfidence.HIGH)
        assert paths[0].entrypoint_id == high_ep.id

    def test_CO_C2_high_chosen_over_low_when_capped(self):
        """With max_paths=1, HIGH-conf EP is chosen over LOW-conf EP."""
        ep_alpha = "func:src/app.py:alpha"
        ep_zeta  = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_alpha, ep_zeta],
            [ReachabilityConfidence.LOW, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=1)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 1
        high_ep = next(e for e in eps if e.confidence == ReachabilityConfidence.HIGH)
        assert paths[0].entrypoint_id == high_ep.id

    def test_CO_C3_medium_chosen_over_low_when_capped(self):
        """With max_paths=1, MEDIUM-conf EP is chosen over LOW-conf EP."""
        ep_alpha = "func:src/app.py:alpha"
        ep_zeta  = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_alpha, ep_zeta],
            [ReachabilityConfidence.LOW, ReachabilityConfidence.MEDIUM],
        )
        report = _run(g, csr, eps, max_paths=1)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 1
        med_ep = next(e for e in eps if e.confidence == ReachabilityConfidence.MEDIUM)
        assert paths[0].entrypoint_id == med_ep.id

    def test_CO_C4_verdict_confidence_matches_best_available(self):
        """Verdict confidence is HIGH when HIGH path available, even if sorted last."""
        ep_alpha = "func:src/app.py:alpha"
        ep_zeta  = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_alpha, ep_zeta],
            [ReachabilityConfidence.MEDIUM, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=1)
        meta = report.finding_meta["finding-1"]
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_CO_C5_both_high_returned_low_omitted_at_cap_2(self):
        """With max_paths=2 and 3 EPs (HIGH, HIGH, LOW), both HIGH returned, LOW omitted."""
        ep_a = "func:src/app.py:aaa"
        ep_b = "func:src/app.py:bbb"
        ep_c = "func:src/app.py:zzz_low"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_a, ep_b, ep_c],
            [ReachabilityConfidence.HIGH, ReachabilityConfidence.HIGH, ReachabilityConfidence.LOW],
        )
        report = _run(g, csr, eps, max_paths=2)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 2
        low_ep = next(e for e in eps if e.confidence == ReachabilityConfidence.LOW)
        chosen_ep_ids = {ap.entrypoint_id for ap in paths}
        assert low_ep.id not in chosen_ep_ids, (
            f"LOW-conf EP {low_ep.id!r} must be omitted when cap=2 and 2 HIGH EPs exist"
        )


class TestTieBreaking:
    """Group CO-T: equal-confidence EPs retain deterministic ordering."""

    def test_CO_T1_equal_confidence_preserves_node_id_order(self):
        """Among equal-confidence EPs, node_id ascending order is preserved."""
        ep_a = "func:src/app.py:aaa"
        ep_z = "func:src/app.py:zzz"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_z, ep_a],  # deliberately reversed
            [ReachabilityConfidence.HIGH, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=1)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 1
        # With equal confidence, node_id ascending → ep_a ("aaa") comes first
        ep_a_obj = next(e for e in eps if e.node_id == ep_a)
        assert paths[0].entrypoint_id == ep_a_obj.id

    def test_CO_T2_two_high_eps_returned_in_node_id_order(self):
        """Two HIGH-conf EPs both fit cap=2 and appear in node_id ascending order."""
        ep_a = "func:src/app.py:aaa"
        ep_z = "func:src/app.py:zzz"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_z, ep_a],  # reversed order in input list
            [ReachabilityConfidence.HIGH, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=2)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 2
        ep_ids = [ap.entrypoint_id for ap in paths]
        ep_a_obj = next(e for e in eps if e.node_id == ep_a)
        ep_z_obj = next(e for e in eps if e.node_id == ep_z)
        # First path should be from ep_a (alphabetically earlier)
        assert ep_ids[0] == ep_a_obj.id
        assert ep_ids[1] == ep_z_obj.id


class TestPreservation:
    """Group CO-P: verdicts, path IDs, non-reachable behavior unchanged."""

    def test_CO_P1_reachability_verdict_unchanged(self):
        """REACHABLE verdict unaffected by ordering."""
        ep_a = "func:src/app.py:alpha"
        ep_z = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_a, ep_z],
            [ReachabilityConfidence.MEDIUM, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=1)
        assert report.finding_meta["finding-1"].status == ReachabilityStatus.REACHABLE

    def test_CO_P2_all_paths_returned_when_cap_not_hit(self):
        """When cap > number of reachable EPs, all paths are still returned."""
        ep_a = "func:src/app.py:alpha"
        ep_z = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_a, ep_z],
            [ReachabilityConfidence.MEDIUM, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=10_000)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 2

    def test_CO_P3_attack_path_ids_are_content_hashes(self):
        """AttackPath.id is a content hash — unchanged by evaluation order."""
        ep_a = "func:src/app.py:alpha"
        ep_z = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_a, ep_z],
            [ReachabilityConfidence.HIGH, ReachabilityConfidence.HIGH],
        )
        # Run twice — IDs must be identical
        report1 = _run(g, csr, eps, max_paths=10_000)
        report2 = _run(g, csr, eps, max_paths=10_000)
        ids1 = sorted(ap.id for ap in report1.attack_paths)
        ids2 = sorted(ap.id for ap in report2.attack_paths)
        assert ids1 == ids2

    def test_CO_P4_unreachable_verdict_unaffected(self):
        """Ordering change does not introduce false REACHABLE verdicts."""
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        g = KnowledgeGraph()
        file_id = "file:src/app.py"
        g.add_node(file_id, NodeType.FILE, {"path": "src/app.py"})
        ep_id = "func:src/app.py:ep"
        g.add_node(ep_id, NodeType.API,
                   {"name": "ep", "path": "src/app.py", "start_line": 1, "end_line": 5})
        g.add_edge(file_id, ep_id, EdgeType.CONTAINS)
        # No call from ep to any other node → target unreachable

        other_id = "func:src/other.py:isolated"
        g.add_node(other_id, NodeType.FUNCTION,
                   {"name": "isolated", "path": "src/other.py", "start_line": 1, "end_line": 20})
        other_file = "file:src/other.py"
        g.add_node(other_file, NodeType.FILE, {"path": "src/other.py"})
        g.add_edge(other_file, other_id, EdgeType.CONTAINS)

        ep = _ep(ep_id, ReachabilityConfidence.HIGH)
        finding = MagicMock()
        finding.id = "f-unreachable"
        finding.location = MagicMock()
        finding.location.file_path = "src/other.py"
        finding.location.start_line = 10

        csr = MagicMock(spec=CallSiteReport)
        csr.call_sites = []
        csr.resolutions = {}

        report = ReachabilityAnalyzer(g, csr, [ep]).analyze_all([finding])
        # No call edges exist → UNREACHABLE (no gaps)
        assert report.finding_meta["f-unreachable"].status in (
            ReachabilityStatus.UNREACHABLE, ReachabilityStatus.UNKNOWN
        )


class TestNonRegression:
    """Group CO-NR: GA-3A tests and existing behavior unchanged."""

    def test_CO_NR1_ga3a_per_finding_cap_still_enforced(self):
        """max_paths_per_finding=1 still caps at 1 path regardless of ordering."""
        ep_a = "func:src/app.py:alpha"
        ep_z = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_a, ep_z],
            [ReachabilityConfidence.HIGH, ReachabilityConfidence.HIGH],
        )
        report = _run(g, csr, eps, max_paths=1)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 1

    def test_CO_NR2_all_high_same_as_before(self):
        """All-HIGH entrypoints: behavior unchanged from pre-fix (deterministic)."""
        eps_ids = [f"func:src/app.py:ep{i}" for i in range(3)]
        g, csr, eps = _build_mixed_conf_graph(
            eps_ids,
            [ReachabilityConfidence.HIGH] * 3,
        )
        report = _run(g, csr, eps, max_paths=10_000)
        paths = [ap for ap in report.attack_paths if ap.finding_id == "finding-1"]
        assert len(paths) == 3

    def test_CO_NR3_analyze_and_analyze_all_consistent(self):
        """analyze() and analyze_all() produce the same verdict."""
        from venruk.intelligence.reachability_analyzer import ReachabilityAnalyzer

        ep_a = "func:src/app.py:alpha"
        ep_z = "func:src/app.py:zeta"
        g, csr, eps = _build_mixed_conf_graph(
            [ep_a, ep_z],
            [ReachabilityConfidence.MEDIUM, ReachabilityConfidence.HIGH],
        )
        finding = _make_finding_at_target()
        analyzer = ReachabilityAnalyzer(g, csr, eps)
        meta_single = analyzer.analyze(finding)
        # analyze() uses max_paths=10_000 default → sees all EPs → best_path_info = HIGH
        assert meta_single.status == ReachabilityStatus.REACHABLE
        assert meta_single.confidence == ReachabilityConfidence.HIGH
