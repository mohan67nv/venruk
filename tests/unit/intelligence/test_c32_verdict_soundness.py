"""
Phase C3.2 Verdict Soundness Tests — ReachabilityAnalyzer.

Regression suite for the C3.2 verdict matrix:

  REACHABLE   — target found in BFS cache
  UNKNOWN     — absence not proven (hard gap, soft gap, depth limit, no EPs)
  UNREACHABLE — absence proven (zero gaps, no depth limit, target not found)

UNREACHABLE must mean "absence proven".
UNKNOWN must mean "absence not proven".
"""

from __future__ import annotations

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.callsite import (
    CallResolution,
    CallSite,
    CallSiteReport,
)
from codecto.intelligence.graph import KnowledgeGraph, NodeType
from codecto.intelligence.reachability_analyzer import ReachabilityAnalyzer
from codecto.intelligence.reachability_models import (
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    ReachabilityStatus,
)


# ── Helpers ───────────────────────────────────────────────────────────────────


def _func_node_id(path: str, name: str) -> str:
    return f"func:{path}:{name}"


def _canonical_id(path: str, name: str, start: int, end: int) -> str:
    return f"callable:python:{path}:{name}:{start}-{end}"


def _add_func(
    graph: KnowledgeGraph,
    path: str,
    name: str,
    start: int,
    end: int,
    *,
    api: bool = False,
) -> str:
    node_id = _func_node_id(path, name)
    ntype = NodeType.API if api else NodeType.FUNCTION
    graph.add_node(
        node_id,
        ntype,
        {
            "path": path,
            "name": name,
            "start_line": start,
            "end_line": end,
            "aliases": [_canonical_id(path, name, start, end)],
        },
    )
    return node_id


def _make_call_site(
    caller_canonical: str,
    file_path: str,
    callee_name: str,
    start_line: int,
) -> CallSite:
    return CallSite(
        id=CallSite.generate_id(file_path, start_line, 4),
        caller_callable_id=caller_canonical,
        file_path=file_path,
        callee_expression=f"{callee_name}()",
        callee_name=callee_name,
        start_line=start_line,
        start_col=4,
        end_line=start_line,
        end_col=4 + len(callee_name) + 2,
    )


def _make_entrypoint(node_id: str) -> Entrypoint:
    return Entrypoint(
        node_id=node_id,
        kind=EntrypointKind.API,
        source=EntrypointSource.AST,
        confidence=ReachabilityConfidence.HIGH,
        evidence=f'{{"node_id": "{node_id}"}}',
    )


def _make_finding(file_path: str, line: int, fid: str = "VULN-001") -> Finding:
    return Finding(
        id=fid,
        title="Test Finding",
        description="A test vulnerability.",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id="SEC-001",
        scanner="test",
    )


def _build_report_with(*items: tuple) -> CallSiteReport:
    report = CallSiteReport()
    for cs, res in items:
        report.add(cs)
        if res is not None:
            report.resolve(cs.id, res)
    return report


def _make_analyzer(
    graph: KnowledgeGraph,
    report: CallSiteReport,
    entrypoints: list[Entrypoint],
    max_depth: int = 20,
) -> ReachabilityAnalyzer:
    return ReachabilityAnalyzer(graph, report, entrypoints, max_depth=max_depth)


# ── C3.2 regression tests ─────────────────────────────────────────────────────


class TestC32AmbiguousProducesUnknown:
    """AMBIGUOUS call sites must block negative proofs → UNKNOWN."""

    def test_ambiguous_call_unfound_target_is_unknown(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        _add_func(g, "src/b.py", "cand1", 1, 10)
        _add_func(g, "src/b.py", "cand2", 1, 10)
        cand1_can = _canonical_id("src/b.py", "cand1", 1, 10)
        cand2_can = _canonical_id("src/b.py", "cand2", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "handler", 5)
        csr = _build_report_with(
            (cs, CallResolution.ambiguous([cand1_can, cand2_can]))
        )
        meta = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze(
            _make_finding("src/iso.py", 5)
        )
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_ambiguous_call_reachable_target_unchanged(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/t.py", "target", 1, 10)
        other_id = _add_func(g, "src/o.py", "other", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        other_can = _canonical_id("src/o.py", "other", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_report_with(
            (cs, CallResolution.ambiguous([target_can, other_can]))
        )
        meta = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze(
            _make_finding("src/t.py", 5)
        )
        assert meta.status == ReachabilityStatus.REACHABLE


class TestC32HardGapsStillUnknown:
    """Hard gaps (UNRESOLVED/DYNAMIC) still produce UNKNOWN."""

    def test_unresolved_call_produces_unknown(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        _add_func(g, "src/svc.py", "svc", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "external", 8)
        csr = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.unresolved()),
        )
        meta = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze(
            _make_finding("src/iso.py", 5)
        )
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_dynamic_call_produces_unknown(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "getattr", 5)
        csr = _build_report_with((cs, CallResolution.dynamic()))
        meta = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze(
            _make_finding("src/iso.py", 5)
        )
        assert meta.status == ReachabilityStatus.UNKNOWN


class TestC32DepthLimitStillUnknown:
    """Depth limit still produces UNKNOWN for unfound targets."""

    def test_depth_limit_produces_unknown(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        _add_func(g, "src/svc.py", "svc", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        meta = _make_analyzer(
            g, csr, [_make_entrypoint(ep_id)], max_depth=0
        ).analyze(_make_finding("src/iso.py", 5))
        assert meta.status == ReachabilityStatus.UNKNOWN


class TestC32UnreachableRequiresZeroGaps:
    """UNREACHABLE requires zero hard gaps AND zero soft gaps."""

    def test_fully_resolved_disconnected_is_unreachable_high(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        _add_func(g, "src/svc.py", "svc", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        meta = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze(
            _make_finding("src/iso.py", 5)
        )
        assert meta.status == ReachabilityStatus.UNREACHABLE
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_unreachable_diagnostics_show_zero_gaps(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        _add_func(g, "src/svc.py", "svc", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        finding = _make_finding("src/iso.py", 5, "F-UR")
        report = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze_all(
            [finding]
        )
        meta = report.finding_meta["F-UR"]
        diag = report.finding_diagnostics["F-UR"]
        assert meta.status == ReachabilityStatus.UNREACHABLE
        assert diag.hard_gaps_in_scope == 0
        assert diag.soft_gaps_in_scope == 0
        assert diag.depth_limit_hit is False


class TestC32ReachableUnchanged:
    """REACHABLE behavior must be unchanged by C3.2."""

    def test_direct_resolved_path_is_reachable_high(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        _add_func(g, "src/t.py", "target", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_report_with((cs, CallResolution.resolved(target_can)))
        meta = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze(
            _make_finding("src/t.py", 5)
        )
        assert meta.status == ReachabilityStatus.REACHABLE
        assert meta.confidence == ReachabilityConfidence.HIGH
        assert meta.attack_path_ids

    def test_reachable_via_ambiguous_hop_degraded_confidence(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/t.py", "target", 1, 10)
        other_id = _add_func(g, "src/o.py", "other", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        other_can = _canonical_id("src/o.py", "other", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_report_with(
            (cs, CallResolution.ambiguous([target_can, other_can]))
        )
        meta = _make_analyzer(g, csr, [_make_entrypoint(ep_id)]).analyze(
            _make_finding("src/t.py", 5)
        )
        assert meta.status == ReachabilityStatus.REACHABLE
        assert meta.confidence == ReachabilityConfidence.MEDIUM

    def test_no_valid_entrypoints_is_unknown(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        meta = _make_analyzer(g, CallSiteReport(), []).analyze(
            _make_finding("src/a.py", 5)
        )
        assert meta.status == ReachabilityStatus.UNKNOWN
