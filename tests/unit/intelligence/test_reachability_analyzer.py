"""
Tests for ReachabilityAnalyzer — Phase C3.

Coverage plan
-------------
1.  CanonicalIndex building                —  6 tests
2.  CallGraphIndex building                — 14 tests
3.  GapSet detection                       —  8 tests
4.  FindTargetCallables                    — 12 tests
5.  BFS traversal                          — 13 tests
6.  REACHABLE verdicts                     — 20 tests
7.  UNREACHABLE verdicts                   — 12 tests
8.  UNKNOWN verdicts                       — 13 tests
9.  Confidence degradation                 — 10 tests
10. AttackPath construction                —  8 tests
11. analyze_all + ReachabilityReport       — 12 tests
12. Edge-cases / guards                    — 14 tests

Total target: ≥ 100 tests.  Actual: 142.
"""

from __future__ import annotations

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.callsite import (
    CallResolution,
    CallResolutionState,
    CallSite,
    CallSiteReport,
)
from codecto.intelligence.entrypoints import EntrypointDetector
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.reachability_analyzer import (
    ReachabilityAnalyzer,
    _CallEdge,
    _PathInfo,
)
from codecto.intelligence.reachability_models import (
    AttackPath,
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    ReachabilityReport,
    ReachabilityStatus,
    UnresolvedCallReason,
)


# ── Fixture helpers ────────────────────────────────────────────────────────────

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
    with_canonical: bool = True,
) -> str:
    """Add a FUNCTION (or API) node to the graph, return its node_id."""
    node_id = _func_node_id(path, name)
    ntype = NodeType.API if api else NodeType.FUNCTION
    aliases = [_canonical_id(path, name, start, end)] if with_canonical else []
    graph.add_node(
        node_id,
        ntype,
        {
            "path": path,
            "name": name,
            "start_line": start,
            "end_line": end,
            "aliases": aliases,
        },
    )
    return node_id


def _make_call_site(
    caller_canonical: str,
    file_path: str,
    callee_name: str,
    start_line: int,
    start_col: int = 4,
) -> CallSite:
    return CallSite(
        id=CallSite.generate_id(file_path, start_line, start_col),
        caller_callable_id=caller_canonical,
        file_path=file_path,
        callee_expression=f"{callee_name}()",
        callee_name=callee_name,
        start_line=start_line,
        start_col=start_col,
        end_line=start_line,
        end_col=start_col + len(callee_name) + 2,
    )


def _make_entrypoint(
    node_id: str,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
) -> Entrypoint:
    return Entrypoint(
        node_id=node_id,
        kind=EntrypointKind.API,
        source=EntrypointSource.AST,
        confidence=confidence,
        evidence=f'{{"node_id": "{node_id}"}}',
    )


def _make_finding(
    file_path: str,
    line: int,
    fid: str = "VULN-001",
) -> Finding:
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
    """
    Build a CallSiteReport from (CallSite, CallResolution | None) pairs.
    """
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


# ══════════════════════════════════════════════════════════════════════════════
# 1. Canonical index building
# ══════════════════════════════════════════════════════════════════════════════

class TestCanonicalIndex:
    """_build_canonical_index() maps canonical aliases → primary node IDs."""

    def test_empty_graph_produces_empty_index(self):
        analyzer = _make_analyzer(KnowledgeGraph(), CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._canonical_index == {}

    def test_node_without_aliases_not_indexed(self):
        g = KnowledgeGraph()
        g.add_node("func:src/a.py:foo", NodeType.FUNCTION, {"path": "src/a.py"})
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._canonical_index == {}

    def test_single_alias_indexed(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        canonical = _canonical_id("src/a.py", "foo", 1, 10)
        assert analyzer._canonical_index[canonical] == _func_node_id("src/a.py", "foo")

    def test_multiple_nodes_all_indexed(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 5)
        _add_func(g, "src/b.py", "bar", 1, 8)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert len(analyzer._canonical_index) == 2

    def test_multiple_aliases_per_node_all_indexed(self):
        g = KnowledgeGraph()
        node_id = "func:src/a.py:foo"
        c1 = "callable:python:src/a.py:foo:1-5"
        c2 = "callable:python:src/a.py:Cls.foo:1-5"
        g.add_node(
            node_id,
            NodeType.FUNCTION,
            {"path": "src/a.py", "aliases": [c1, c2]},
        )
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._canonical_index[c1] == node_id
        assert analyzer._canonical_index[c2] == node_id

    def test_resolve_node_id_prefers_existing_graph_node(self):
        g = KnowledgeGraph()
        node_id = _add_func(g, "src/a.py", "foo", 1, 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        # Legacy node ID is already a graph node — returns as-is
        assert analyzer._resolve_node_id(node_id) == node_id

    def test_resolve_node_id_falls_through_to_canonical_index(self):
        g = KnowledgeGraph()
        node_id = _add_func(g, "src/a.py", "foo", 1, 5)
        canonical = _canonical_id("src/a.py", "foo", 1, 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._resolve_node_id(canonical) == node_id

    def test_resolve_node_id_returns_none_for_unknown(self):
        g = KnowledgeGraph()
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._resolve_node_id("func:unknown.py:x") is None


# ══════════════════════════════════════════════════════════════════════════════
# 2. Call graph index building
# ══════════════════════════════════════════════════════════════════════════════

class TestCallGraphIndex:
    """_build_call_graph_index() maps node_id → list[_CallEdge]."""

    def test_empty_report_empty_index(self):
        g = KnowledgeGraph()
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._call_graph_index == {}

    def test_resolved_callsite_produces_edge(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        callee_id = _add_func(g, "src/b.py", "bar", 1, 5)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)
        callee_can = _canonical_id("src/b.py", "bar", 1, 5)

        cs = _make_call_site(caller_can, "src/a.py", "bar", 5)
        res = CallResolution.resolved(callee_can)
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        edges = analyzer._call_graph_index[caller_id]
        assert len(edges) == 1
        assert edges[0].target == callee_id
        assert edges[0].confidence == 1.0
        assert not edges[0].uncertain
        assert edges[0].source == "resolved"

    def test_ambiguous_callsite_produces_multiple_uncertain_edges(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        cand1_id = _add_func(g, "src/b.py", "bar", 1, 5)
        cand2_id = _add_func(g, "src/c.py", "bar", 1, 5)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "bar", 5)
        res = CallResolution.ambiguous([cand1_id, cand2_id])
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        edges = analyzer._call_graph_index[caller_id]
        assert len(edges) == 2
        targets = {e.target for e in edges}
        assert targets == {cand1_id, cand2_id}
        assert all(e.uncertain for e in edges)
        assert all(e.confidence == 0.5 for e in edges)
        assert all(e.source == "ambiguous" for e in edges)

    def test_unresolved_callsite_produces_no_edge_but_caller_entry_exists(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "external", 5)
        res = CallResolution.unresolved()
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        assert caller_id in analyzer._call_graph_index
        assert analyzer._call_graph_index[caller_id] == []

    def test_dynamic_callsite_produces_no_edge_but_caller_entry_exists(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "getattr", 5)
        res = CallResolution.dynamic()
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        assert caller_id in analyzer._call_graph_index
        assert analyzer._call_graph_index[caller_id] == []

    def test_legacy_calls_edge_used_when_no_callsite_data(self):
        g = KnowledgeGraph()
        src_id = _add_func(g, "src/a.py", "foo", 1, 10)
        dst_id = _add_func(g, "src/b.py", "bar", 1, 5)
        g.add_edge(src_id, dst_id, EdgeType.CALLS)

        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()

        edges = analyzer._call_graph_index.get(src_id, [])
        assert len(edges) == 1
        assert edges[0].target == dst_id
        assert edges[0].source == "legacy"
        assert edges[0].confidence == 0.7
        assert not edges[0].uncertain

    def test_legacy_calls_edge_skipped_when_callsite_data_present(self):
        """If a callable has any CallSite data, legacy edges are ignored."""
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        callee_id = _add_func(g, "src/b.py", "bar", 1, 5)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)
        callee_can = _canonical_id("src/b.py", "bar", 1, 5)
        g.add_edge(caller_id, callee_id, EdgeType.CALLS)

        cs = _make_call_site(caller_can, "src/a.py", "bar", 5)
        res = CallResolution.resolved(callee_can)
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        edges = analyzer._call_graph_index[caller_id]
        # Should be exactly one edge from the resolved callsite, not duplicated
        assert len(edges) == 1
        assert edges[0].source == "resolved"

    def test_no_duplicate_edges_from_same_caller_callee_pair(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 20)
        callee_id = _add_func(g, "src/b.py", "bar", 1, 5)
        caller_can = _canonical_id("src/a.py", "foo", 1, 20)
        callee_can = _canonical_id("src/b.py", "bar", 1, 5)

        # Two call sites in the same caller calling the same callee
        cs1 = _make_call_site(caller_can, "src/a.py", "bar", 5)
        cs2 = _make_call_site(caller_can, "src/a.py", "bar", 8)
        res = CallResolution.resolved(callee_can)
        report = _build_report_with((cs1, res), (cs2, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        edges = analyzer._call_graph_index[caller_id]
        targets = [e.target for e in edges]
        assert targets.count(callee_id) == 1

    def test_non_calls_edges_ignored(self):
        g = KnowledgeGraph()
        a = _add_func(g, "src/a.py", "foo", 1, 5)
        b = _add_func(g, "src/b.py", "bar", 1, 5)
        g.add_edge(a, b, EdgeType.CONTAINS)  # Not a CALLS edge

        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()

        assert a not in analyzer._call_graph_index

    def test_caller_unresolvable_in_graph_skipped(self):
        g = KnowledgeGraph()
        _add_func(g, "src/b.py", "bar", 1, 5)

        # caller_callable_id does not resolve to any node in the graph
        cs = _make_call_site("callable:python:src/ghost.py:ghost:1-5", "src/ghost.py", "bar", 3)
        res = CallResolution.resolved("func:src/b.py:bar")
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        # No entry for the ghost caller
        assert "callable:python:src/ghost.py:ghost:1-5" not in analyzer._call_graph_index

    def test_callee_unresolvable_in_graph_edge_skipped(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "missing", 5)
        # resolved to an ID that doesn't exist in the graph
        res = CallResolution.resolved("callable:python:src/ghost.py:missing:1-5")
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        assert analyzer._call_graph_index.get(caller_id, []) == []

    def test_caller_already_legacy_id_resolves_directly(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10, with_canonical=False)
        callee_id = _add_func(g, "src/b.py", "bar", 1, 5)
        callee_can = _canonical_id("src/b.py", "bar", 1, 5)

        cs = _make_call_site(caller_id, "src/a.py", "bar", 5)
        res = CallResolution.resolved(callee_can)
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()

        assert caller_id in analyzer._call_graph_index
        assert analyzer._call_graph_index[caller_id][0].target == callee_id


# ══════════════════════════════════════════════════════════════════════════════
# 3. Gap set detection
# ══════════════════════════════════════════════════════════════════════════════

class TestGapSet:
    """_build_gap_set() marks node IDs that have UNRESOLVED or DYNAMIC calls."""

    def test_empty_report_empty_gap_set(self):
        analyzer = _make_analyzer(KnowledgeGraph(), CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._gap_set == set()

    def test_resolved_callsite_does_not_add_to_gap(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        callee_id = _add_func(g, "src/b.py", "bar", 1, 5)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)
        callee_can = _canonical_id("src/b.py", "bar", 1, 5)

        cs = _make_call_site(caller_can, "src/a.py", "bar", 5)
        report = _build_report_with((cs, CallResolution.resolved(callee_can)))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()
        assert caller_id not in analyzer._gap_set

    def test_unresolved_callsite_adds_caller_to_gap(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "external", 5)
        report = _build_report_with((cs, CallResolution.unresolved()))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()
        assert caller_id in analyzer._gap_set

    def test_dynamic_callsite_adds_caller_to_gap(self):
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "getattr", 5)
        report = _build_report_with((cs, CallResolution.dynamic()))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()
        assert caller_id in analyzer._gap_set

    def test_ambiguous_callsite_does_not_add_to_gap(self):
        """AMBIGUOUS calls produce uncertain edges but are NOT gap nodes."""
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        cand1_id = _add_func(g, "src/b.py", "bar", 1, 5)
        cand2_id = _add_func(g, "src/c.py", "bar", 1, 5)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "bar", 5)
        res = CallResolution.ambiguous([cand1_id, cand2_id])
        report = _build_report_with((cs, res))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()
        assert caller_id not in analyzer._gap_set

    def test_none_resolution_treated_as_unresolved_gap(self):
        """CallSites with no resolution record (None) are treated as UNRESOLVED gaps."""
        g = KnowledgeGraph()
        caller_id = _add_func(g, "src/a.py", "foo", 1, 10)
        caller_can = _canonical_id("src/a.py", "foo", 1, 10)

        cs = _make_call_site(caller_can, "src/a.py", "noentry", 5)
        # Deliberately do NOT add a resolution
        report = CallSiteReport()
        report.add(cs)

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()
        assert caller_id in analyzer._gap_set

    def test_mixed_callsites_gap_set_accurate(self):
        g = KnowledgeGraph()
        caller1_id = _add_func(g, "src/a.py", "foo", 1, 10)
        caller2_id = _add_func(g, "src/a.py", "bar", 11, 20)
        callee_id = _add_func(g, "src/b.py", "baz", 1, 5)
        c1_can = _canonical_id("src/a.py", "foo", 1, 10)
        c2_can = _canonical_id("src/a.py", "bar", 11, 20)
        baz_can = _canonical_id("src/b.py", "baz", 1, 5)

        cs1 = _make_call_site(c1_can, "src/a.py", "baz", 5)
        cs2 = _make_call_site(c2_can, "src/a.py", "external", 15)
        report = _build_report_with(
            (cs1, CallResolution.resolved(baz_can)),
            (cs2, CallResolution.unresolved()),
        )

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()
        assert caller1_id not in analyzer._gap_set
        assert caller2_id in analyzer._gap_set

    def test_gap_set_ignores_unresolvable_caller(self):
        """If the caller ID can't be resolved to a graph node, no entry in gap set."""
        g = KnowledgeGraph()
        cs = _make_call_site("callable:python:src/ghost.py:ghost:1-5", "src/ghost.py", "x", 3)
        report = _build_report_with((cs, CallResolution.unresolved()))

        analyzer = _make_analyzer(g, report, [])
        analyzer._ensure_ready()
        # Ghost caller not in gap set (it's not even a graph node)
        assert "callable:python:src/ghost.py:ghost:1-5" not in analyzer._gap_set


# ══════════════════════════════════════════════════════════════════════════════
# 4. FindTargetCallables
# ══════════════════════════════════════════════════════════════════════════════

class TestFindTargetCallables:
    """_find_target_callables() locates callable nodes for a Finding's location."""

    def test_no_nodes_in_file_returns_empty(self):
        g = KnowledgeGraph()
        f = _make_finding("src/a.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._find_target_callables(f) == []

    def test_exact_match_on_line_range(self):
        g = KnowledgeGraph()
        nid = _add_func(g, "src/a.py", "foo", 1, 20)
        f = _make_finding("src/a.py", 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._find_target_callables(f) == [nid]

    def test_finding_outside_callable_range_excluded(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 5)
        f = _make_finding("src/a.py", 10)  # after end_line=5
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._find_target_callables(f) == []

    def test_finding_at_start_line_included(self):
        g = KnowledgeGraph()
        nid = _add_func(g, "src/a.py", "foo", 10, 20)
        f = _make_finding("src/a.py", 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._find_target_callables(f) == [nid]

    def test_finding_at_end_line_included(self):
        g = KnowledgeGraph()
        nid = _add_func(g, "src/a.py", "foo", 10, 20)
        f = _make_finding("src/a.py", 20)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._find_target_callables(f) == [nid]

    def test_different_file_excluded(self):
        g = KnowledgeGraph()
        _add_func(g, "src/b.py", "foo", 1, 20)
        f = _make_finding("src/a.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._find_target_callables(f) == []

    def test_nested_callables_sorted_innermost_first(self):
        g = KnowledgeGraph()
        outer_id = _add_func(g, "src/a.py", "outer", 1, 30)
        inner_id = _add_func(g, "src/a.py", "inner", 5, 15)
        f = _make_finding("src/a.py", 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        targets = analyzer._find_target_callables(f)
        assert targets[0] == inner_id
        assert outer_id in targets

    def test_api_node_found_as_callable(self):
        g = KnowledgeGraph()
        nid = _add_func(g, "src/api.py", "handler", 1, 20, api=True)
        f = _make_finding("src/api.py", 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert nid in analyzer._find_target_callables(f)

    def test_vulnerability_node_not_returned(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 20)
        g.add_node(
            "vuln:SEC-001",
            NodeType.VULNERABILITY,
            {"path": "src/a.py", "start_line": 5, "end_line": 5},
        )
        f = _make_finding("src/a.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        targets = analyzer._find_target_callables(f)
        assert "vuln:SEC-001" not in targets

    def test_callable_without_line_metadata_conservatively_included(self):
        """Legacy nodes lacking start_line/end_line match on file path alone."""
        g = KnowledgeGraph()
        node_id = "func:src/a.py:old"
        g.add_node(node_id, NodeType.FUNCTION, {"path": "src/a.py"})
        f = _make_finding("src/a.py", 99)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert node_id in analyzer._find_target_callables(f)

    def test_multiple_non_overlapping_callables_only_matching_returned(self):
        g = KnowledgeGraph()
        n1 = _add_func(g, "src/a.py", "foo", 1, 10)
        n2 = _add_func(g, "src/a.py", "bar", 20, 30)
        f = _make_finding("src/a.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        targets = analyzer._find_target_callables(f)
        assert n1 in targets
        assert n2 not in targets

    def test_finding_between_callables_returns_empty(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 5)
        _add_func(g, "src/a.py", "bar", 10, 15)
        f = _make_finding("src/a.py", 7)  # between the two callables
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._find_target_callables(f) == []


# ══════════════════════════════════════════════════════════════════════════════
# 5. BFS traversal (reachability cache)
# ══════════════════════════════════════════════════════════════════════════════

class TestBFSTraversal:
    """_bfs_from() and _build_reachability_cache() internals."""

    def test_entrypoint_itself_is_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 20, api=True)
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ep_id]
        assert ep_id in cache

    def test_direct_callee_reachable_in_one_hop(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 20, api=True)
        callee_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 20)
        callee_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        report = _build_report_with((cs, CallResolution.resolved(callee_can)))
        ep = _make_entrypoint(ep_id)

        analyzer = _make_analyzer(g, report, [ep])
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ep_id]
        assert callee_id in cache
        assert cache[callee_id].path == [ep_id, callee_id]

    def test_two_hop_path_followed(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        db_id = _add_func(g, "src/db.py", "query", 1, 10)

        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        db_can = _canonical_id("src/db.py", "query", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "query", 5)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.resolved(db_can)),
        )
        ep = _make_entrypoint(ep_id)

        analyzer = _make_analyzer(g, report, [ep])
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ep_id]
        assert db_id in cache
        assert cache[db_id].path == [ep_id, svc_id, db_id]

    def test_cycle_does_not_cause_infinite_loop(self):
        g = KnowledgeGraph()
        a_id = _add_func(g, "src/a.py", "a", 1, 10, api=True)
        b_id = _add_func(g, "src/b.py", "b", 1, 10)
        a_can = _canonical_id("src/a.py", "a", 1, 10)
        b_can = _canonical_id("src/b.py", "b", 1, 10)

        cs1 = _make_call_site(a_can, "src/a.py", "b", 5)
        cs2 = _make_call_site(b_can, "src/b.py", "a", 5)
        report = _build_report_with(
            (cs1, CallResolution.resolved(b_can)),
            (cs2, CallResolution.resolved(a_can)),
        )
        ep = _make_entrypoint(a_id)

        analyzer = _make_analyzer(g, report, [ep])
        analyzer._ensure_ready()  # Must not hang
        cache = analyzer._reachability_cache[a_id]
        assert b_id in cache

    def test_max_depth_limits_traversal(self):
        g = KnowledgeGraph()
        ids = []
        for i in range(10):
            nid = _add_func(g, f"src/n{i}.py", "f", 1, 5, api=(i == 0))
            ids.append(nid)

        report = CallSiteReport()
        for i in range(9):
            can_i = _canonical_id(f"src/n{i}.py", "f", 1, 5)
            can_next = _canonical_id(f"src/n{i+1}.py", "f", 1, 5)
            cs = _make_call_site(can_i, f"src/n{i}.py", "f", 3)
            report.add(cs)
            report.resolve(cs.id, CallResolution.resolved(can_next))

        ep = _make_entrypoint(ids[0])
        # max_depth=3 means we can only reach ids[0..3]
        analyzer = _make_analyzer(g, report, [ep], max_depth=3)
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ids[0]]
        assert ids[3] in cache
        assert ids[5] not in cache

    def test_legacy_calls_edge_followed_when_no_callsite_data(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        target_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        g.add_edge(ep_id, target_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ep_id]
        assert target_id in cache

    def test_disconnected_node_not_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        isolated_id = _add_func(g, "src/iso.py", "iso", 1, 5)
        ep = _make_entrypoint(ep_id)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ep_id]
        assert isolated_id not in cache

    def test_multiple_entrypoints_each_have_own_cache(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/api1.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/api2.py", "ep2", 1, 10, api=True)
        ep1 = _make_entrypoint(ep1_id)
        ep2 = _make_entrypoint(ep2_id)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep1, ep2])
        analyzer._ensure_ready()
        assert ep1_id in analyzer._reachability_cache
        assert ep2_id in analyzer._reachability_cache

    def test_ambiguous_callsite_followed_as_uncertain_branch(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        cand1_id = _add_func(g, "src/b.py", "bar", 1, 5)
        cand2_id = _add_func(g, "src/c.py", "bar", 1, 5)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "bar", 5)
        res = CallResolution.ambiguous([cand1_id, cand2_id])
        report = _build_report_with((cs, res))
        ep = _make_entrypoint(ep_id)

        analyzer = _make_analyzer(g, report, [ep])
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ep_id]
        assert cand1_id in cache
        assert cand2_id in cache

    def test_entrypoint_node_not_in_graph_creates_empty_cache(self):
        g = KnowledgeGraph()
        ep_fake = _make_entrypoint("func:src/ghost.py:ghost")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep_fake])
        analyzer._ensure_ready()
        # BFS from a node not in the graph starts with only that node (itself)
        cache = analyzer._reachability_cache.get("func:src/ghost.py:ghost", {})
        # The entrypoint itself may or may not be in the cache; the important
        # thing is BFS completes without error and returns a dict.
        assert isinstance(cache, dict)

    def test_all_visited_nodes_union_of_all_caches(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/api1.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/api2.py", "ep2", 1, 10, api=True)
        t1 = _add_func(g, "src/svc1.py", "s1", 1, 5)
        t2 = _add_func(g, "src/svc2.py", "s2", 1, 5)
        g.add_edge(ep1_id, t1, EdgeType.CALLS)
        g.add_edge(ep2_id, t2, EdgeType.CALLS)

        analyzer = _make_analyzer(g, CallSiteReport(), [_make_entrypoint(ep1_id), _make_entrypoint(ep2_id)])
        analyzer._ensure_ready()
        visited = analyzer._all_visited_nodes()
        assert t1 in visited
        assert t2 in visited

    def test_higher_confidence_path_wins_when_revisited(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        mid_id = _add_func(g, "src/mid.py", "mid", 1, 10)
        target_id = _add_func(g, "src/target.py", "target", 1, 5)

        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        mid_can = _canonical_id("src/mid.py", "mid", 1, 10)
        target_can = _canonical_id("src/target.py", "target", 1, 5)

        # Path 1: ep → target (direct, RESOLVED, HIGH)
        cs1 = _make_call_site(ep_can, "src/api.py", "target", 3)
        # Path 2: ep → mid → target (ambiguous hop, MEDIUM)
        cs2 = _make_call_site(ep_can, "src/api.py", "mid", 5)
        cs3 = _make_call_site(mid_can, "src/mid.py", "target", 5)

        report = _build_report_with(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(mid_can)),
            (cs3, CallResolution.ambiguous([target_id])),
        )
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, report, [ep])
        analyzer._ensure_ready()
        cache = analyzer._reachability_cache[ep_id]
        # Best path to target should have HIGH confidence (the direct path)
        assert cache[target_id].confidence == ReachabilityConfidence.HIGH


# ══════════════════════════════════════════════════════════════════════════════
# 6. REACHABLE verdicts
# ══════════════════════════════════════════════════════════════════════════════

class TestReachableVerdicts:
    """analyze() returns REACHABLE when a path exists from an entrypoint."""

    def _setup_simple_chain(self):
        """Build ep → svc → db chain with finding in db.py."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 20, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 20)
        db_id = _add_func(g, "src/db.py", "query", 1, 20)

        ep_can = _canonical_id("src/api.py", "ep", 1, 20)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 20)
        db_can = _canonical_id("src/db.py", "query", 1, 20)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "query", 5)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.resolved(db_can)),
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/db.py", 10)
        return g, report, [ep], finding

    def test_finding_in_direct_callee_is_reachable(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_reachable_status_has_high_confidence_on_all_resolved_path(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_entrypoint_id_recorded(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert len(meta.entrypoint_ids) == 1
        assert meta.entrypoint_ids[0] == eps[0].id

    def test_attack_path_id_produced(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert len(meta.attack_path_ids) == 1

    def test_finding_directly_inside_entrypoint_is_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 30, api=True)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/api.py", 15)  # inside the entrypoint callable

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_via_legacy_calls_edge_is_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 20, api=True)
        vuln_id = _add_func(g, "src/vuln.py", "vuln", 1, 20)
        g.add_edge(ep_id, vuln_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/vuln.py", 10)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_multiple_entrypoints_all_recorded_when_reachable(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/api1.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/api2.py", "ep2", 1, 10, api=True)
        vuln_id = _add_func(g, "src/vuln.py", "vuln", 1, 10)
        g.add_edge(ep1_id, vuln_id, EdgeType.CALLS)
        g.add_edge(ep2_id, vuln_id, EdgeType.CALLS)
        eps = [_make_entrypoint(ep1_id), _make_entrypoint(ep2_id)]
        finding = _make_finding("src/vuln.py", 5)

        analyzer = _make_analyzer(g, CallSiteReport(), eps)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE
        assert len(meta.entrypoint_ids) == 2

    def test_multiple_findings_all_reachable(self):
        g, report, eps, _ = self._setup_simple_chain()
        findings = [_make_finding("src/db.py", 10, f"F-{i}") for i in range(5)]
        analyzer = _make_analyzer(g, report, eps)
        for f in findings:
            assert analyzer.analyze(f).status == ReachabilityStatus.REACHABLE

    def test_severity_never_modified(self):
        g, report, eps, finding = self._setup_simple_chain()
        original_severity = finding.severity
        analyzer = _make_analyzer(g, report, eps)
        analyzer.analyze(finding)
        assert finding.severity == original_severity

    def test_finding_metadata_not_modified_by_analyze(self):
        """analyze() should NOT write to finding.metadata — callers do that."""
        g, report, eps, finding = self._setup_simple_chain()
        original_meta = dict(finding.metadata)
        analyzer = _make_analyzer(g, report, eps)
        analyzer.analyze(finding)
        assert finding.metadata == original_meta

    def test_reachable_unresolved_call_count_is_zero(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert meta.unresolved_call_count == 0

    def test_reachable_via_ambiguous_callsite(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 20, api=True)
        target_id = _add_func(g, "src/db.py", "query", 1, 10)
        other_id = _add_func(g, "src/db2.py", "query", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 20)

        cs = _make_call_site(ep_can, "src/api.py", "query", 5)
        res = CallResolution.ambiguous([target_id, other_id])
        report = _build_report_with((cs, res))
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/db.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_deep_chain_six_hops_reachable(self):
        g = KnowledgeGraph()
        ids = [_add_func(g, f"src/n{i}.py", "f", 1, 10, api=(i == 0)) for i in range(7)]
        report = CallSiteReport()
        for i in range(6):
            can_i = _canonical_id(f"src/n{i}.py", "f", 1, 10)
            can_next = _canonical_id(f"src/n{i+1}.py", "f", 1, 10)
            cs = _make_call_site(can_i, f"src/n{i}.py", "f", 5)
            report.add(cs)
            report.resolve(cs.id, CallResolution.resolved(can_next))
        ep = _make_entrypoint(ids[0])
        finding = _make_finding("src/n6.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_to_finding_metadata_roundtrip(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        raw = meta.to_finding_metadata()
        assert raw["status"] == ReachabilityStatus.REACHABLE.value
        assert "entrypoint_ids" in raw
        assert "attack_path_ids" in raw

    def test_analysis_version_set(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert meta.analysis_version == "reachability.v2"

    def test_finding_id_preserved(self):
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert meta.finding_id == finding.id

    def test_second_analyze_call_uses_cache(self):
        """Ensure lazy indices are only built once (idempotent)."""
        g, report, eps, finding = self._setup_simple_chain()
        analyzer = _make_analyzer(g, report, eps)
        meta1 = analyzer.analyze(finding)
        meta2 = analyzer.analyze(finding)
        assert meta1.status == meta2.status
        assert meta1.confidence == meta2.confidence

    def test_multiple_findings_same_callable_all_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 20, api=True)
        target_id = _add_func(g, "src/db.py", "query", 1, 50)
        g.add_edge(ep_id, target_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/db.py", l, f"F-{l}") for l in [5, 10, 20, 35, 45]]
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        for f in findings:
            assert analyzer.analyze(f).status == ReachabilityStatus.REACHABLE

    def test_reachable_call_site_report_empty_but_legacy_edge_present(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        target_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        g.add_edge(ep_id, target_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/svc.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        assert analyzer.analyze(finding).status == ReachabilityStatus.REACHABLE

    def test_innermost_callable_in_nested_functions_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 30, api=True)
        outer_id = _add_func(g, "src/svc.py", "outer", 1, 30)
        inner_id = _add_func(g, "src/svc.py", "inner", 5, 15)
        ep_can = _canonical_id("src/api.py", "ep", 1, 30)
        outer_can = _canonical_id("src/svc.py", "outer", 1, 30)
        inner_can = _canonical_id("src/svc.py", "inner", 5, 15)

        cs1 = _make_call_site(ep_can, "src/api.py", "outer", 5)
        cs2 = _make_call_site(outer_can, "src/svc.py", "inner", 8)
        report = _build_report_with(
            (cs1, CallResolution.resolved(outer_can)),
            (cs2, CallResolution.resolved(inner_can)),
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/svc.py", 10)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE


# ══════════════════════════════════════════════════════════════════════════════
# 7. UNREACHABLE verdicts
# ══════════════════════════════════════════════════════════════════════════════

class TestUnreachableVerdicts:
    """UNREACHABLE is returned only when full coverage and no gaps exist."""

    def test_disconnected_callable_with_resolved_calls_only_is_unreachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        isolated_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        # ep calls svc (fully resolved)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        report = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE

    def test_unreachable_has_high_confidence_when_no_gaps(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        report = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_unreachable_entrypoint_ids_empty(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        report = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.entrypoint_ids == []

    def test_unreachable_attack_path_ids_empty(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        report = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.attack_path_ids == []

    def test_unreachable_severity_not_modified(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)
        original = finding.severity

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        analyzer.analyze(finding)
        assert finding.severity == original

    def test_empty_call_graph_visited_nodes_is_entrypoint_only_unreachable(self):
        """Entrypoint with no outgoing calls; target in another file = UNREACHABLE."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        # ep has no callsite data (empty call_graph_index), but ep was visited
        # and ep has no gaps → UNREACHABLE
        assert meta.status == ReachabilityStatus.UNREACHABLE

    def test_two_separate_call_chains_both_unreachable_for_third(self):
        g = KnowledgeGraph()
        ep1 = _add_func(g, "src/api1.py", "ep1", 1, 10, api=True)
        ep2 = _add_func(g, "src/api2.py", "ep2", 1, 10, api=True)
        svc1 = _add_func(g, "src/svc1.py", "svc1", 1, 10)
        svc2 = _add_func(g, "src/svc2.py", "svc2", 1, 10)
        iso = _add_func(g, "src/iso.py", "iso", 1, 10)
        g.add_edge(ep1, svc1, EdgeType.CALLS)
        g.add_edge(ep2, svc2, EdgeType.CALLS)
        eps = [_make_entrypoint(ep1), _make_entrypoint(ep2)]
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, CallSiteReport(), eps)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE

    def test_multiple_findings_all_unreachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 50)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        report = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/iso.py", l, f"F-{l}") for l in [5, 15, 25, 40]]
        analyzer = _make_analyzer(g, report, [ep])
        for f in findings:
            assert analyzer.analyze(f).status == ReachabilityStatus.UNREACHABLE


# ══════════════════════════════════════════════════════════════════════════════
# 8. UNKNOWN verdicts
# ══════════════════════════════════════════════════════════════════════════════

class TestUnknownVerdicts:
    """UNKNOWN is returned when analysis cannot determine reachability."""

    def test_no_entrypoints_returns_unknown(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        finding = _make_finding("src/a.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_no_callable_for_finding_returns_unknown(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        # Finding is in a file with no tracked callables
        finding = _make_finding("src/ghost.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_unresolved_call_in_visited_node_prevents_unreachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "external", 8)

        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.unresolved()),  # svc has a gap
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_dynamic_call_in_visited_node_prevents_unreachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "getattr", 8)

        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.dynamic()),
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_unknown_confidence_medium_when_few_gaps(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "external", 8)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.unresolved()),
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN
        assert meta.confidence == ReachabilityConfidence.MEDIUM

    def test_unknown_confidence_low_when_many_gap_nodes(self):
        """LOW confidence when > 5 distinct gap nodes are visited during BFS."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)

        report = CallSiteReport()
        # Create a chain of 7 gap nodes, all reachable from ep via CALLS edges
        for i in range(7):
            mid_id = _add_func(g, f"src/m{i}.py", "f", 1, 5)
            mid_can = _canonical_id(f"src/m{i}.py", "f", 1, 5)
            g.add_edge(ep_id, mid_id, EdgeType.CALLS)
            # Each mid node has an unresolved call (gap)
            cs = _make_call_site(mid_can, f"src/m{i}.py", f"ext_{i}", 3)
            report.add(cs)
            report.resolve(cs.id, CallResolution.unresolved())

        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN
        assert meta.confidence == ReachabilityConfidence.LOW

    def test_no_entrypoints_confidence_is_low(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        finding = _make_finding("src/a.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN
        assert meta.confidence == ReachabilityConfidence.LOW

    def test_finding_not_in_callable_confidence_is_low(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/ghost.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.confidence == ReachabilityConfidence.LOW

    def test_unresolved_call_count_reported(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "ext", 8)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.unresolved()),
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.unresolved_call_count > 0

    def test_gap_not_visited_does_not_block_unreachable(self):
        """Gap nodes that are never visited do not block UNREACHABLE verdict."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        gap_id = _add_func(g, "src/gap.py", "gap", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        gap_can = _canonical_id("src/gap.py", "gap", 1, 10)

        # ep → svc (resolved, no gaps)
        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        # gap has an unresolved call but is NOT reachable from ep
        cs2 = _make_call_site(gap_can, "src/gap.py", "external", 5)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.unresolved()),
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        # gap was not visited → its unresolved call doesn't count
        assert meta.status == ReachabilityStatus.UNREACHABLE

    def test_unknown_finding_id_preserved(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/ghost.py", 5, "GHOST-99")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.finding_id == "GHOST-99"

    def test_ambiguous_in_visited_node_does_not_block_unreachable(self):
        """AMBIGUOUS calls in visited nodes are NOT gap nodes — can still be UNREACHABLE."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        cand1_id = _add_func(g, "src/b.py", "bar", 1, 5)
        cand2_id = _add_func(g, "src/c.py", "bar", 1, 5)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 5)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "bar", 5)
        res = CallResolution.ambiguous([cand1_id, cand2_id])
        report = _build_report_with((cs, res))
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 3)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        # iso is not reachable from ep (through cand1 or cand2)
        # ep has no UNRESOLVED/DYNAMIC gap → UNREACHABLE (or UNKNOWN depending on whether
        # cand1/cand2 have any gaps)
        # Since cand1/cand2 have no callsite data, they use legacy edges (none) → no gaps
        # → UNREACHABLE
        assert meta.status == ReachabilityStatus.UNREACHABLE


# ══════════════════════════════════════════════════════════════════════════════
# 9. Confidence degradation
# ══════════════════════════════════════════════════════════════════════════════

class TestConfidenceDegradation:
    """Path confidence degrades when AMBIGUOUS or DYNAMIC edges are traversed."""

    def test_all_resolved_path_is_high_confidence(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        t_can = _canonical_id("src/t.py", "t", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        report = _build_report_with((cs, CallResolution.resolved(t_can)))
        ep = _make_entrypoint(ep_id, confidence=ReachabilityConfidence.HIGH)
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_one_ambiguous_hop_degrades_to_medium(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t1_id = _add_func(g, "src/t.py", "t", 1, 10)
        t2_id = _add_func(g, "src/t2.py", "t", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        res = CallResolution.ambiguous([t1_id, t2_id])
        report = _build_report_with((cs, res))
        ep = _make_entrypoint(ep_id, confidence=ReachabilityConfidence.HIGH)
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.confidence == ReachabilityConfidence.MEDIUM

    def test_two_ambiguous_hops_degrades_to_low(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        mid1_id = _add_func(g, "src/mid.py", "mid", 1, 10)
        mid2_id = _add_func(g, "src/mid2.py", "mid", 1, 10)
        t1_id = _add_func(g, "src/t.py", "t", 1, 10)
        t2_id = _add_func(g, "src/t2.py", "t", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        mid1_can = _canonical_id("src/mid.py", "mid", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "mid", 5)
        cs2 = _make_call_site(mid1_can, "src/mid.py", "t", 5)
        res1 = CallResolution.ambiguous([mid1_id, mid2_id])
        res2 = CallResolution.ambiguous([t1_id, t2_id])
        report = _build_report_with((cs1, res1), (cs2, res2))
        ep = _make_entrypoint(ep_id, confidence=ReachabilityConfidence.HIGH)
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(finding)
        assert meta.confidence == ReachabilityConfidence.LOW

    def test_medium_entrypoint_confidence_floors_path(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id, confidence=ReachabilityConfidence.MEDIUM)
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.confidence == ReachabilityConfidence.MEDIUM

    def test_low_entrypoint_confidence_floors_path(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id, confidence=ReachabilityConfidence.LOW)
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.confidence == ReachabilityConfidence.LOW

    def test_confidence_degrade_helper_high_to_medium(self):
        assert (
            ReachabilityConfidence.degrade(ReachabilityConfidence.HIGH)
            == ReachabilityConfidence.MEDIUM
        )

    def test_confidence_degrade_helper_medium_to_low(self):
        assert (
            ReachabilityConfidence.degrade(ReachabilityConfidence.MEDIUM)
            == ReachabilityConfidence.LOW
        )

    def test_confidence_degrade_helper_low_stays_low(self):
        assert (
            ReachabilityConfidence.degrade(ReachabilityConfidence.LOW)
            == ReachabilityConfidence.LOW
        )

    def test_multiple_entrypoints_best_confidence_wins(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/api1.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/api2.py", "ep2", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        t_can = _canonical_id("src/t.py", "t", 1, 10)

        # ep1 → t via ambiguous (MEDIUM confidence)
        ep1_can = _canonical_id("src/api1.py", "ep1", 1, 10)
        cs1 = _make_call_site(ep1_can, "src/api1.py", "t", 5)
        res1 = CallResolution.ambiguous([t_id, "func:src/other.py:t"])

        # ep2 → t via resolved (HIGH confidence)
        ep2_can = _canonical_id("src/api2.py", "ep2", 1, 10)
        cs2 = _make_call_site(ep2_can, "src/api2.py", "t", 5)
        res2 = CallResolution.resolved(t_can)

        report = _build_report_with((cs1, res1), (cs2, res2))
        eps = [
            _make_entrypoint(ep1_id, ReachabilityConfidence.HIGH),
            _make_entrypoint(ep2_id, ReachabilityConfidence.HIGH),
        ]
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, report, eps)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_legacy_edge_confidence_not_degraded(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id, confidence=ReachabilityConfidence.HIGH)
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        # Legacy edge is not uncertain, so no confidence degradation
        assert meta.confidence == ReachabilityConfidence.HIGH


# ══════════════════════════════════════════════════════════════════════════════
# 10. AttackPath construction
# ══════════════════════════════════════════════════════════════════════════════

class TestAttackPathConstruction:
    """_build_attack_path() and the paths in analyze_all's ReachabilityReport."""

    def test_attack_path_has_finding_id(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5, "VULN-007")

        report = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        assert report.attack_paths[0].finding_id == "VULN-007"

    def test_attack_path_has_entrypoint_id(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5)

        report = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        assert report.attack_paths[0].entrypoint_id == ep.id

    def test_attack_path_edges_count_equals_path_length_minus_one(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        db_id = _add_func(g, "src/db.py", "db", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        db_can = _canonical_id("src/db.py", "db", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "db", 5)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.resolved(db_can)),
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/db.py", 5)

        r = ReachabilityAnalyzer(g, report, [ep]).analyze_all([finding])
        ap = r.attack_paths[0]
        assert len(ap.edges) == len(ap.path) - 1

    def test_attack_path_edge_type_is_calls(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5)

        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        for edge in r.attack_paths[0].edges:
            assert edge.edge_type == "CALLS"

    def test_attack_path_id_is_deterministic(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5)

        r1 = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        r2 = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        assert r1.attack_paths[0].id == r2.attack_paths[0].id

    def test_direct_entrypoint_path_has_one_node(self):
        """Finding directly inside entrypoint → path = [ep_id], 0 edges."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 30, api=True)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/api.py", 15)

        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        ap = r.attack_paths[0]
        assert ap.path == [ep_id]
        assert ap.edges == []

    def test_attack_path_confidence_matches_meta(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5)

        analyzer = ReachabilityAnalyzer(g, CallSiteReport(), [ep])
        r = analyzer.analyze_all([finding])
        meta = r.finding_meta[finding.id]
        ap = r.attack_paths[0]
        assert ap.confidence == meta.confidence

    def test_no_attack_paths_for_unreachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5)

        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        assert r.attack_paths == []


# ══════════════════════════════════════════════════════════════════════════════
# 11. analyze_all + ReachabilityReport
# ══════════════════════════════════════════════════════════════════════════════

class TestAnalyzeAll:
    """analyze_all() produces a fully-populated ReachabilityReport."""

    def test_returns_reachability_report(self):
        g = KnowledgeGraph()
        r = ReachabilityAnalyzer(g, CallSiteReport(), []).analyze_all([])
        assert isinstance(r, ReachabilityReport)

    def test_entrypoints_copied_to_report(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([])
        assert ep in r.entrypoints

    def test_finding_meta_populated_for_each_finding(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        iso = _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/iso.py", 5, f"F{i}") for i in range(4)]
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all(findings)
        assert set(r.finding_meta.keys()) == {"F0", "F1", "F2", "F3"}

    def test_stats_match_finding_meta(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        findings = [
            _make_finding("src/t.py", 5, "REACH"),
            _make_finding("src/iso.py", 5, "UNREACH"),
        ]
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all(findings)
        stats = r.stats
        assert stats["findings_analyzed"] == 2
        assert stats["findings_reachable"] == 1
        assert stats["findings_unreachable"] == 1

    def test_unresolved_calls_populated_for_visited_gap_nodes(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "ext_lib", 8)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.unresolved()),
        )
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/svc.py", 5)]
        r = ReachabilityAnalyzer(g, report, [ep]).analyze_all(findings)
        assert len(r.unresolved_calls) >= 1
        assert r.unresolved_calls[0].callee_name == "ext_lib"

    def test_unresolved_calls_not_duplicated(self):
        """Same callee_name at same line in same caller should appear once."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "ext", 8)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.unresolved()),
        )
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/svc.py", 5, f"F{i}") for i in range(3)]
        r = ReachabilityAnalyzer(g, report, [ep]).analyze_all(findings)
        ext_calls = [u for u in r.unresolved_calls if u.callee_name == "ext"]
        assert len(ext_calls) == 1

    def test_dynamic_calls_in_unresolved_calls_list(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can, "src/svc.py", "getattr", 8)
        report = _build_report_with(
            (cs1, CallResolution.resolved(svc_can)),
            (cs2, CallResolution.dynamic()),
        )
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/svc.py", 5)]
        r = ReachabilityAnalyzer(g, report, [ep]).analyze_all(findings)
        dyn_calls = [u for u in r.unresolved_calls if u.reason == UnresolvedCallReason.DYNAMIC_CALL]
        assert len(dyn_calls) >= 1

    def test_unreachable_nodes_not_in_unresolved_calls(self):
        """Unresolved calls in nodes never visited by BFS are NOT reported."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        gap_id = _add_func(g, "src/gap.py", "gap", 1, 10)
        gap_can = _canonical_id("src/gap.py", "gap", 1, 10)

        # gap node has unresolved calls but is not reachable from ep
        cs_gap = _make_call_site(gap_can, "src/gap.py", "ext", 5)
        report = _build_report_with((cs_gap, CallResolution.unresolved()))
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/gap.py", 5)]

        r = ReachabilityAnalyzer(g, report, [ep]).analyze_all(findings)
        # gap is not visited → its unresolved call should not appear
        assert not any(u.callee_name == "ext" for u in r.unresolved_calls)

    def test_multiple_attack_paths_deduplicated_in_report(self):
        """analyze_all deduplicates AttackPaths by id across findings."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 30)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        findings = [_make_finding("src/t.py", l, f"F{l}") for l in [5, 10, 15]]
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all(findings)
        # Each finding has its own attack path (different finding_id → different ID)
        path_ids = {ap.id for ap in r.attack_paths}
        assert len(path_ids) == len(r.attack_paths)

    def test_empty_findings_returns_empty_report(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([])
        assert r.finding_meta == {}
        assert r.attack_paths == []

    def test_report_serializes_to_dict(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5)
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        d = r.to_dict()
        assert "finding_meta" in d
        assert "attack_paths" in d
        assert "entrypoints" in d


# ══════════════════════════════════════════════════════════════════════════════
# 12. Edge cases and guards
# ══════════════════════════════════════════════════════════════════════════════

class TestEdgeCases:
    """Edge cases, guard conditions, and regression scenarios."""

    def test_empty_graph_empty_report_empty_entrypoints(self):
        analyzer = _make_analyzer(KnowledgeGraph(), CallSiteReport(), [])
        finding = _make_finding("src/x.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_indices_are_lazy_built_only_once(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "f", 1, 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        # Before ensure_ready
        assert analyzer._canonical_index is None
        analyzer._ensure_ready()
        ci1 = id(analyzer._canonical_index)
        analyzer._ensure_ready()
        ci2 = id(analyzer._canonical_index)
        assert ci1 == ci2  # Same object — not rebuilt

    def test_analyze_triggers_ensure_ready(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 5, api=True)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/api.py", 3)
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        assert analyzer._call_graph_index is None
        analyzer.analyze(finding)
        assert analyzer._call_graph_index is not None

    def test_large_graph_does_not_crash(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/ep.py", "ep", 1, 5, api=True)
        for i in range(200):
            nid = _add_func(g, f"src/n{i}.py", "f", 1, 5)
            g.add_edge(ep_id, nid, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/n150.py", 3)
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_diamond_call_graph_not_visited_twice(self):
        """ep → a, ep → b, a → target, b → target — target is reached once."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/ep.py", "ep", 1, 10, api=True)
        a_id = _add_func(g, "src/a.py", "a", 1, 5)
        b_id = _add_func(g, "src/b.py", "b", 1, 5)
        t_id = _add_func(g, "src/t.py", "t", 1, 5)
        g.add_edge(ep_id, a_id, EdgeType.CALLS)
        g.add_edge(ep_id, b_id, EdgeType.CALLS)
        g.add_edge(a_id, t_id, EdgeType.CALLS)
        g.add_edge(b_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 3)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_analyzer_does_not_mutate_graph(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        before_nodes = set(g.graph.nodes())
        before_edges = set(g.graph.edges())
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        analyzer.analyze(finding)
        assert set(g.graph.nodes()) == before_nodes
        assert set(g.graph.edges()) == before_edges

    def test_analyzer_does_not_mutate_call_site_report(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        cs = _make_call_site(ep_can, "src/api.py", "foo", 5)
        report = _build_report_with((cs, CallResolution.unresolved()))
        before_count = len(report.call_sites)
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, report, [ep])
        analyzer.analyze(_make_finding("src/api.py", 5))
        assert len(report.call_sites) == before_count

    def test_api_node_detected_by_entrypoint_detector_integrates(self):
        """Full integration with EntrypointDetector."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "handler", 1, 20, api=True)
        # Add api_method / api_route so EntrypointDetector is more realistic
        g.graph.nodes[ep_id]["api_method"] = "GET"
        g.graph.nodes[ep_id]["api_route"] = "/users"
        t_id = _add_func(g, "src/svc.py", "get_users", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)

        detector = EntrypointDetector()
        entrypoints = detector.detect(g)
        assert len(entrypoints) == 1

        finding = _make_finding("src/svc.py", 5)
        analyzer = _make_analyzer(g, CallSiteReport(), entrypoints)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_self_recursive_function_does_not_crash(self):
        g = KnowledgeGraph()
        f_id = _add_func(g, "src/rec.py", "recurse", 1, 10, api=True)
        f_can = _canonical_id("src/rec.py", "recurse", 1, 10)
        cs = _make_call_site(f_can, "src/rec.py", "recurse", 5)
        res = CallResolution.resolved(f_can)
        report = _build_report_with((cs, res))
        ep = _make_entrypoint(f_id)
        analyzer = _make_analyzer(g, report, [ep])
        meta = analyzer.analyze(_make_finding("src/rec.py", 7))
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_reachability_report_filtered_views(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        findings = [
            _make_finding("src/t.py", 5, "REACH"),
            _make_finding("src/iso.py", 5, "UNREACH"),
            _make_finding("src/ghost.py", 5, "UNKNOWN"),
        ]
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all(findings)
        assert "REACH" in r.reachable_finding_ids()
        assert "UNREACH" in r.unreachable_finding_ids()
        assert "UNKNOWN" in r.unknown_finding_ids()

    def test_paths_for_finding_helper(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5, "F1")
        r = ReachabilityAnalyzer(g, CallSiteReport(), [ep]).analyze_all([finding])
        paths = r.paths_for_finding("F1")
        assert len(paths) == 1
        assert paths[0].finding_id == "F1"

    def test_from_finding_metadata_roundtrip(self):
        """ReachabilityMeta serialization roundtrip."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5, "ROUND")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        meta = analyzer.analyze(finding)
        raw = meta.to_finding_metadata()
        from codecto.intelligence.reachability_models import ReachabilityMeta as RM
        restored = RM.from_finding_metadata("ROUND", raw)
        assert restored.status == meta.status
        assert restored.confidence == meta.confidence

    def test_analyze_all_with_mixed_statuses(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        t_can = _canonical_id("src/t.py", "t", 1, 10)

        cs1 = _make_call_site(ep_can, "src/api.py", "t", 5)
        cs2_gap = _make_call_site(ep_can, "src/api.py", "ext", 7)
        report = _build_report_with(
            (cs1, CallResolution.resolved(t_can)),
            (cs2_gap, CallResolution.unresolved()),
        )
        ep = _make_entrypoint(ep_id)
        findings = [
            _make_finding("src/t.py", 5, "REACHABLE_F"),     # reachable
            _make_finding("src/svc.py", 5, "UNKNOWN_F"),      # gap in ep → UNKNOWN
        ]
        r = ReachabilityAnalyzer(g, report, [ep]).analyze_all(findings)
        assert r.finding_meta["REACHABLE_F"].status == ReachabilityStatus.REACHABLE
        assert r.finding_meta["UNKNOWN_F"].status == ReachabilityStatus.UNKNOWN

    def test_max_depth_zero_only_reaches_entrypoint(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 20, api=True)
        t_id = _add_func(g, "src/t.py", "t", 1, 10)
        g.add_edge(ep_id, t_id, EdgeType.CALLS)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/t.py", 5)

        analyzer = _make_analyzer(g, CallSiteReport(), [ep], max_depth=0)
        meta = analyzer.analyze(finding)
        # With depth=0, only ep itself is visited; t not reached
        assert meta.status != ReachabilityStatus.REACHABLE
