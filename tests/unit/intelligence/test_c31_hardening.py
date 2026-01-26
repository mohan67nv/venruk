"""
Phase C3.1 Hardening Tests — ReachabilityAnalyzer.

One test class per hardening item.  Each class focuses exclusively on the
behavior introduced by that item; existing C3 tests remain unchanged.

Item → class mapping:
  1. Finding Lookup Index          → TestFindingLookupIndex
  2. Ghost Entrypoint Protection   → TestGhostEntrypointProtection
  3. Alias Collision Safe Res.     → TestAliasCollisionSafeResolution
  4. Depth Limit Safety            → TestDepthLimitSafety
  5. Ambiguous Calls as Soft Gaps  → TestAmbiguousCallsSoftGaps
  6. Reachability Audit Metadata   → TestReachabilityAuditMetadata
  7. Replace assert Guards         → TestReplaceAssertGuards
  8. Cache Global Visited Set      → TestCacheGlobalVisitedSet

Total target: ≥ 56 new hardening tests.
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
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.reachability_analyzer import (
    ReachabilityAnalyzer,
    _CallEdge,
)
from codecto.intelligence.reachability_models import (
    EntrypointKind,
    EntrypointSource,
    Entrypoint,
    FindingDiagnostics,
    ReachabilityConfidence,
    ReachabilityReport,
    ReachabilityStatus,
)


# ── Fixture helpers (identical signatures to test_reachability_analyzer.py) ───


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


def _add_func_extra_alias(
    graph: KnowledgeGraph,
    path: str,
    name: str,
    start: int,
    end: int,
    *,
    extra_alias: str,
    api: bool = False,
) -> str:
    """Add a func node with a standard canonical alias PLUS an extra alias."""
    node_id = _func_node_id(path, name)
    ntype = NodeType.API if api else NodeType.FUNCTION
    canonical = _canonical_id(path, name, start, end)
    graph.add_node(
        node_id,
        ntype,
        {
            "path": path,
            "name": name,
            "start_line": start,
            "end_line": end,
            "aliases": [canonical, extra_alias],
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
# 1. Finding Lookup Index
# ══════════════════════════════════════════════════════════════════════════════

class TestFindingLookupIndex:
    """
    Item 1: _file_callable_index is built once and _find_target_callables uses
    it for O(1) file lookup rather than an O(N) full graph scan.
    """

    def test_index_is_built_after_ensure_ready(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._file_callable_index is not None

    def test_index_contains_correct_file(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        _add_func(g, "src/b.py", "bar", 1, 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        idx = analyzer._file_callable_index
        assert "src/a.py" in idx
        assert "src/b.py" in idx

    def test_index_lookup_for_unknown_file_returns_empty(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        result = analyzer._file_callable_index.get("nonexistent.py", [])
        assert result == []

    def test_find_target_uses_index_correct_callable(self):
        g = KnowledgeGraph()
        foo_id = _add_func(g, "src/a.py", "foo", 1, 20)
        bar_id = _add_func(g, "src/b.py", "bar", 1, 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        finding = _make_finding("src/a.py", 5)
        result = analyzer._find_target_callables(finding)
        assert foo_id in result
        assert bar_id not in result

    def test_innermost_callable_sorts_first(self):
        """Nested function (smaller span) appears before outer function."""
        g = KnowledgeGraph()
        outer_id = _add_func(g, "src/a.py", "outer", 1, 50)
        inner_id = _add_func(g, "src/a.py", "inner", 10, 20)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        finding = _make_finding("src/a.py", 15)
        result = analyzer._find_target_callables(finding)
        # inner (span=10) must come before outer (span=49)
        assert result.index(inner_id) < result.index(outer_id)

    def test_legacy_node_without_line_metadata_matches_last(self):
        """Legacy nodes (no start_line/end_line) sort AFTER real nodes."""
        g = KnowledgeGraph()
        # Real node: lines 1–20
        real_id = _add_func(g, "src/a.py", "real_fn", 1, 20)
        # Legacy node: no line metadata
        legacy_id = "func:src/a.py:legacy_fn"
        g.add_node(legacy_id, NodeType.FUNCTION, {"path": "src/a.py", "name": "legacy_fn"})
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        finding = _make_finding("src/a.py", 5)
        result = analyzer._find_target_callables(finding)
        assert real_id in result
        assert legacy_id in result
        assert result.index(real_id) < result.index(legacy_id)

    def test_line_outside_range_not_returned(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 10, 20)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        # Line 5 is before the function
        finding = _make_finding("src/a.py", 5)
        result = analyzer._find_target_callables(finding)
        assert result == []

    def test_index_results_identical_to_brute_force(self):
        """Index and brute-force scan must agree on all findings."""
        g = KnowledgeGraph()
        _add_func(g, "src/api.py", "endpoint", 1, 30)
        _add_func(g, "src/api.py", "helper", 35, 50)
        _add_func(g, "src/svc.py", "process", 5, 15)
        analyzer = _make_analyzer(g, CallSiteReport(), [])

        test_cases = [
            ("src/api.py", 10),
            ("src/api.py", 40),
            ("src/svc.py", 10),
            ("src/other.py", 1),
        ]
        for file_path, line in test_cases:
            f = _make_finding(file_path, line)
            result = analyzer._find_target_callables(f)

            # Brute-force reference
            expected = []
            for nid, data in g.graph.nodes(data=True):
                if data.get("type") not in (NodeType.FUNCTION, NodeType.API):
                    continue
                if data.get("path") != file_path:
                    continue
                s = data.get("start_line", 0) or 0
                e = data.get("end_line", 99_999) or 99_999
                if s <= line <= e:
                    span = (e - s) if (data.get("start_line") and data.get("end_line")) else 10_000
                    expected.append((span, nid))
            expected.sort()
            expected_ids = [nid for _, nid in expected]
            assert result == expected_ids, (
                f"Mismatch for {file_path}:{line}: index={result} brute={expected_ids}"
            )


# ══════════════════════════════════════════════════════════════════════════════
# 2. Ghost Entrypoint Protection
# ══════════════════════════════════════════════════════════════════════════════

class TestGhostEntrypointProtection:
    """
    Item 2: Entrypoints whose node_id is absent from the graph are skipped.
    """

    def test_ghost_entrypoint_not_in_reachability_cache(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "real_ep", 1, 10, api=True)
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")
        analyzer = _make_analyzer(g, CallSiteReport(), [ghost_ep])
        analyzer._ensure_ready()
        assert "func:src/ghost.py:ghost_ep" not in analyzer._reachability_cache

    def test_ghost_entrypoint_recorded_in_ghost_set(self):
        g = KnowledgeGraph()
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")
        analyzer = _make_analyzer(g, CallSiteReport(), [ghost_ep])
        analyzer._ensure_ready()
        assert "func:src/ghost.py:ghost_ep" in analyzer._ghost_entrypoints

    def test_ghost_entrypoints_do_not_produce_unreachable_high(self):
        """
        If ALL entrypoints are ghosts, verdict must be UNKNOWN (not UNREACHABLE).
        Empty visited set cannot prove absence.
        """
        g = KnowledgeGraph()
        target_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")
        analyzer = _make_analyzer(g, CallSiteReport(), [ghost_ep])
        finding = _make_finding("src/svc.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_ghost_plus_real_entrypoint_real_still_works(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        target_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(target_can)))

        real_ep = _make_entrypoint(ep_id)
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")
        analyzer = _make_analyzer(g, csr, [real_ep, ghost_ep])
        finding = _make_finding("src/svc.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_analyze_all_records_ghost_ids_in_report(self):
        g = KnowledgeGraph()
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")
        analyzer = _make_analyzer(g, CallSiteReport(), [ghost_ep])
        report = analyzer.analyze_all([])
        assert "func:src/ghost.py:ghost_ep" in report.ghost_entrypoint_ids

    def test_multiple_ghost_entrypoints_all_recorded(self):
        g = KnowledgeGraph()
        ghosts = [
            _make_entrypoint(f"func:src/ghost_{i}.py:ghost")
            for i in range(3)
        ]
        analyzer = _make_analyzer(g, CallSiteReport(), ghosts)
        analyzer._ensure_ready()
        assert len(analyzer._ghost_entrypoints) == 3

    def test_real_entrypoint_not_in_ghost_set(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        real_ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, CallSiteReport(), [real_ep])
        analyzer._ensure_ready()
        assert ep_id not in analyzer._ghost_entrypoints

    def test_ghost_entrypoint_does_not_add_to_visited_nodes(self):
        g = KnowledgeGraph()
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")
        analyzer = _make_analyzer(g, CallSiteReport(), [ghost_ep])
        analyzer._ensure_ready()
        # All-ghost scenario: no nodes visited
        all_visited = analyzer._all_visited_nodes()
        assert "func:src/ghost.py:ghost_ep" not in all_visited


# ══════════════════════════════════════════════════════════════════════════════
# 3. Alias Collision-Safe Resolution
# ══════════════════════════════════════════════════════════════════════════════

class TestAliasCollisionSafeResolution:
    """
    Item 3: Canonical alias collisions are detected and handled correctly.
    RESOLVED call sites targeting ambiguous aliases are downgraded to
    AMBIGUOUS-style traversal edges.
    """

    def test_unique_alias_not_in_ambiguous_set(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert _canonical_id("src/a.py", "foo", 1, 10) not in analyzer._ambiguous_aliases

    def test_collision_alias_added_to_ambiguous_set(self):
        """Two different graph nodes share the same canonical alias."""
        shared_alias = "callable:python:src/a.py:shared:1-10"
        g = KnowledgeGraph()
        # Node 1 claims the alias
        g.add_node(
            "func:src/a.py:shared_v1",
            NodeType.FUNCTION,
            {"path": "src/a.py", "name": "shared_v1", "aliases": [shared_alias]},
        )
        # Node 2 claims the SAME alias
        g.add_node(
            "func:src/a.py:shared_v2",
            NodeType.FUNCTION,
            {"path": "src/a.py", "name": "shared_v2", "aliases": [shared_alias]},
        )
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert shared_alias in analyzer._ambiguous_aliases

    def test_ambiguous_alias_all_nodes_contains_both(self):
        shared_alias = "callable:python:src/a.py:shared:1-10"
        g = KnowledgeGraph()
        g.add_node(
            "func:src/a.py:shared_v1", NodeType.FUNCTION,
            {"path": "src/a.py", "name": "shared_v1", "aliases": [shared_alias]},
        )
        g.add_node(
            "func:src/a.py:shared_v2", NodeType.FUNCTION,
            {"path": "src/a.py", "name": "shared_v2", "aliases": [shared_alias]},
        )
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        nodes = analyzer._alias_all_nodes[shared_alias]
        assert "func:src/a.py:shared_v1" in nodes
        assert "func:src/a.py:shared_v2" in nodes

    def test_resolved_callsite_with_ambiguous_callee_becomes_two_edges(self):
        """
        A RESOLVED call site whose callee alias is ambiguous must produce
        two AMBIGUOUS-style edges (one per collision node), not one RESOLVED edge.
        """
        shared_alias = "callable:python:src/b.py:handler:1-10"
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        g.add_node(
            "func:src/b.py:handler_v1", NodeType.FUNCTION,
            {"path": "src/b.py", "name": "handler_v1", "aliases": [shared_alias]},
        )
        g.add_node(
            "func:src/b.py:handler_v2", NodeType.FUNCTION,
            {"path": "src/b.py", "name": "handler_v2", "aliases": [shared_alias]},
        )

        cs = _make_call_site(ep_can, "src/api.py", "handler", 5)
        csr = _build_report_with((cs, CallResolution.resolved(shared_alias)))

        analyzer = _make_analyzer(g, csr, [_make_entrypoint(ep_id)])
        analyzer._ensure_ready()

        edges = analyzer._call_graph_index.get(ep_id, [])
        targets = {e.target for e in edges}
        uncertain = [e for e in edges if e.uncertain]
        assert "func:src/b.py:handler_v1" in targets
        assert "func:src/b.py:handler_v2" in targets
        assert len(uncertain) == 2

    def test_reachable_through_ambiguous_alias_collision(self):
        """
        REACHABLE must be returned when any collision node leads to the target,
        even though the resolution was ambiguous.
        """
        shared_alias = "callable:python:src/b.py:handler:1-10"
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        # Only handler_v1 exists in graph this time
        handler_id = "func:src/b.py:handler_v1"
        g.add_node(
            handler_id, NodeType.FUNCTION,
            {"path": "src/b.py", "name": "handler_v1", "aliases": [shared_alias]},
        )
        # Second node with same alias
        g.add_node(
            "func:src/b.py:handler_v2", NodeType.FUNCTION,
            {"path": "src/b.py", "name": "handler_v2", "aliases": [shared_alias]},
        )

        cs = _make_call_site(ep_can, "src/api.py", "handler", 5)
        csr = _build_report_with((cs, CallResolution.resolved(shared_alias)))
        analyzer = _make_analyzer(g, csr, [_make_entrypoint(ep_id)])
        finding = _make_finding("src/b.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_analyze_all_records_ambiguous_alias_ids(self):
        shared_alias = "callable:python:src/a.py:shared:1-10"
        g = KnowledgeGraph()
        g.add_node(
            "func:src/a.py:v1", NodeType.FUNCTION,
            {"path": "src/a.py", "name": "v1", "aliases": [shared_alias]},
        )
        g.add_node(
            "func:src/a.py:v2", NodeType.FUNCTION,
            {"path": "src/a.py", "name": "v2", "aliases": [shared_alias]},
        )
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        report = analyzer.analyze_all([])
        assert shared_alias in report.ambiguous_alias_ids

    def test_no_collision_means_empty_ambiguous_aliases(self):
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        _add_func(g, "src/b.py", "bar", 1, 5)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert len(analyzer._ambiguous_aliases) == 0

    def test_unique_alias_resolves_correctly(self):
        g = KnowledgeGraph()
        node_id = _add_func(g, "src/a.py", "foo", 1, 10)
        canon = _canonical_id("src/a.py", "foo", 1, 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._resolve_node_id(canon) == node_id


# ══════════════════════════════════════════════════════════════════════════════
# 4. Depth Limit Safety
# ══════════════════════════════════════════════════════════════════════════════

class TestDepthLimitSafety:
    """
    Item 4: When BFS hits max_depth, UNREACHABLE must be replaced with UNKNOWN.
    REACHABLE verdicts are unaffected.
    """

    def _make_chain(
        self, length: int
    ) -> tuple[KnowledgeGraph, str, list[str]]:
        """
        Build a call chain of ``length`` functions.
        ep → fn1 → fn2 → … → fn_{length}.
        Returns (graph, ep_canonical_id, [node_ids]).
        """
        g = KnowledgeGraph()
        ids = []
        ep_id = _add_func(g, "src/chain.py", "ep", 1, 10, api=True)
        ids.append(ep_id)
        ep_can = _canonical_id("src/chain.py", "ep", 1, 10)
        prev_can = ep_can

        for i in range(1, length + 1):
            fn_id = _add_func(g, "src/chain.py", f"fn{i}", (i * 20) + 1, (i * 20) + 10)
            fn_can = _canonical_id("src/chain.py", f"fn{i}", (i * 20) + 1, (i * 20) + 10)
            ids.append(fn_id)
            prev_can = fn_can

        return g, ids, ep_can

    def test_bfs_depth_limit_hit_flag_set(self):
        """BFS that truncates sets hit_limit=True for that entrypoint."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        deep_id = _add_func(g, "src/a.py", "deep", 100, 110)
        deep_can = _canonical_id("src/a.py", "deep", 100, 110)

        cs = _make_call_site(ep_can, "src/a.py", "deep", 5)
        csr = _build_report_with((cs, CallResolution.resolved(deep_can)))
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep], max_depth=0)
        analyzer._ensure_ready()
        assert analyzer._depth_limit_hit.get(ep_id) is True

    def test_bfs_no_depth_limit_hit_flag_false(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/a.py", "svc", 20, 30)
        svc_can = _canonical_id("src/a.py", "svc", 20, 30)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep], max_depth=20)
        analyzer._ensure_ready()
        assert analyzer._depth_limit_hit.get(ep_id) is False

    def test_depth_limit_hit_produces_unknown_not_unreachable(self):
        """
        Target not found + depth limit hit → UNKNOWN (cannot assert absence).
        """
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/a.py", "svc", 20, 30)
        svc_can = _canonical_id("src/a.py", "svc", 20, 30)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        # max_depth=0 means only ep itself is visited; svc is unreachable
        analyzer = _make_analyzer(g, csr, [ep], max_depth=0)
        finding = _make_finding("src/iso.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN

    def test_no_depth_limit_unreachable_stays_unreachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/a.py", "svc", 20, 30)
        svc_can = _canonical_id("src/a.py", "svc", 20, 30)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep], max_depth=20)
        finding = _make_finding("src/iso.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_reachable_verdict_unaffected_by_depth_limit(self):
        """
        If target IS reached despite BFS hitting depth limit for other paths,
        the verdict is still REACHABLE.
        """
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        # max_depth=1: ep → svc is within depth limit
        analyzer = _make_analyzer(g, csr, [ep], max_depth=1)
        finding = _make_finding("src/svc.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_depth_limit_diagnostic_recorded(self):
        """FindingDiagnostics.depth_limit_hit reflects the BFS outcome."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/a.py", "svc", 20, 30)
        svc_can = _canonical_id("src/a.py", "svc", 20, 30)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep], max_depth=0)
        finding = _make_finding("src/iso.py", 5, "F-DL")
        report = analyzer.analyze_all([finding])
        diag = report.finding_diagnostics.get("F-DL")
        assert diag is not None
        assert diag.depth_limit_hit is True

    def test_ghost_entrypoints_excluded_from_depth_limit_check(self):
        """
        Ghost entrypoints do not have a depth-limit entry and must not
        cause a KeyError or influence the depth-limit check.
        """
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/a.py", "svc", 20, 30)
        svc_can = _canonical_id("src/a.py", "svc", 20, 30)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        real_ep = _make_entrypoint(ep_id)
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")

        # max_depth=20: real BFS completes without hitting limit
        analyzer = _make_analyzer(g, csr, [real_ep, ghost_ep], max_depth=20)
        finding = _make_finding("src/iso.py", 5)
        meta = analyzer.analyze(finding)
        # Ghost excluded; real EP has full coverage → UNREACHABLE
        assert meta.status == ReachabilityStatus.UNREACHABLE


# ══════════════════════════════════════════════════════════════════════════════
# 5. Ambiguous Calls as Soft Gaps
# ══════════════════════════════════════════════════════════════════════════════

class TestAmbiguousCallsSoftGaps:
    """
    Item 5: AMBIGUOUS call sites add callers to _soft_gap_set.
    When soft gaps are visited and the target is not found,
    UNREACHABLE confidence degrades to MEDIUM.
    """

    def test_ambiguous_caller_in_soft_gap_set(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        cand1_id = _add_func(g, "src/b.py", "cand1", 1, 10)
        cand2_id = _add_func(g, "src/b.py", "cand2", 1, 10)
        cand1_can = _canonical_id("src/b.py", "cand1", 1, 10)
        cand2_can = _canonical_id("src/b.py", "cand2", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "handler", 5)
        csr = _build_report_with(
            (cs, CallResolution.ambiguous([cand1_can, cand2_can]))
        )
        analyzer = _make_analyzer(g, csr, [_make_entrypoint(ep_id)])
        analyzer._ensure_ready()
        assert ep_id in analyzer._soft_gap_set

    def test_resolved_caller_not_in_soft_gap_set(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        analyzer = _make_analyzer(g, csr, [_make_entrypoint(ep_id)])
        analyzer._ensure_ready()
        assert ep_id not in analyzer._soft_gap_set

    def test_unresolved_caller_not_in_soft_gap_set(self):
        """UNRESOLVED callers are in the HARD gap set, not soft gap set."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "unknown_fn", 5)
        csr = CallSiteReport()
        csr.add(cs)
        analyzer = _make_analyzer(g, csr, [_make_entrypoint(ep_id)])
        analyzer._ensure_ready()
        assert ep_id not in analyzer._soft_gap_set
        assert ep_id in analyzer._gap_set

    def test_no_soft_gaps_unreachable_has_high_confidence(self):
        """Without ANY gaps, UNREACHABLE must be HIGH confidence."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep])
        finding = _make_finding("src/iso.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE
        assert meta.confidence == ReachabilityConfidence.HIGH

    def test_soft_gap_visited_degrades_unreachable_to_medium(self):
        """
        When a soft-gap node (AMBIGUOUS caller) is in the visited set and
        target is not found, confidence must degrade from HIGH to MEDIUM.
        """
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        cand1_id = _add_func(g, "src/b.py", "cand1", 1, 10)
        cand2_id = _add_func(g, "src/b.py", "cand2", 1, 10)
        cand1_can = _canonical_id("src/b.py", "cand1", 1, 10)
        cand2_can = _canonical_id("src/b.py", "cand2", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "handler", 5)
        csr = _build_report_with(
            (cs, CallResolution.ambiguous([cand1_can, cand2_can]))
        )
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep])
        finding = _make_finding("src/iso.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE
        assert meta.confidence == ReachabilityConfidence.MEDIUM

    def test_soft_gap_visited_status_remains_unreachable(self):
        """Soft gaps degrade confidence but do NOT change status to UNKNOWN."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        cand1_id = _add_func(g, "src/b.py", "cand1", 1, 10)
        cand2_id = _add_func(g, "src/b.py", "cand2", 1, 10)
        cand1_can = _canonical_id("src/b.py", "cand1", 1, 10)
        cand2_can = _canonical_id("src/b.py", "cand2", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "handler", 5)
        csr = _build_report_with(
            (cs, CallResolution.ambiguous([cand1_can, cand2_can]))
        )
        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep])
        finding = _make_finding("src/iso.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNREACHABLE  # not UNKNOWN

    def test_hard_gap_takes_precedence_over_soft_gap(self):
        """
        When both hard and soft gaps are in visited set, UNKNOWN (hard gap rule)
        must override the soft-gap MEDIUM-confidence rule.
        """
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        # ep → svc (RESOLVED); svc → ? (UNRESOLVED = hard gap)
        svc_can_str = _canonical_id("src/svc.py", "svc", 1, 10)
        cs1 = _make_call_site(ep_can, "src/api.py", "svc", 5)
        cs2 = _make_call_site(svc_can_str, "src/svc.py", "unknown_fn", 5, 8)
        csr = CallSiteReport()
        csr.add(cs1)
        csr.resolve(cs1.id, CallResolution.resolved(svc_can))
        csr.add(cs2)
        # cs2 unresolved (no resolve call)

        ep = _make_entrypoint(ep_id)
        analyzer = _make_analyzer(g, csr, [ep])
        finding = _make_finding("src/iso.py", 5)
        meta = analyzer.analyze(finding)
        assert meta.status == ReachabilityStatus.UNKNOWN  # hard gap wins

    def test_soft_gap_diagnostics_counted(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        cand1_id = _add_func(g, "src/b.py", "cand1", 1, 10)
        cand2_id = _add_func(g, "src/b.py", "cand2", 1, 10)
        cand1_can = _canonical_id("src/b.py", "cand1", 1, 10)
        cand2_can = _canonical_id("src/b.py", "cand2", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "handler", 5)
        csr = _build_report_with(
            (cs, CallResolution.ambiguous([cand1_can, cand2_can]))
        )
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5, "F-SG")
        analyzer = _make_analyzer(g, csr, [ep])
        report = analyzer.analyze_all([finding])
        diag = report.finding_diagnostics.get("F-SG")
        assert diag is not None
        assert diag.soft_gaps_in_scope >= 1


# ══════════════════════════════════════════════════════════════════════════════
# 6. Reachability Audit Metadata
# ══════════════════════════════════════════════════════════════════════════════

class TestReachabilityAuditMetadata:
    """
    Item 6: FindingDiagnostics is populated per finding and stored in
    ReachabilityReport.finding_diagnostics.
    """

    def test_finding_diagnostics_present_in_report(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/svc.py", 5, "F-DIAG")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        report = analyzer.analyze_all([finding])
        assert "F-DIAG" in report.finding_diagnostics

    def test_diagnostics_entrypoints_checked_count(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        # ghost ep
        real_ep = _make_entrypoint(ep_id)
        ghost_ep = _make_entrypoint("func:src/ghost.py:ghost_ep")
        finding = _make_finding("src/svc.py", 5, "F-EC")
        analyzer = _make_analyzer(g, CallSiteReport(), [real_ep, ghost_ep])
        report = analyzer.analyze_all([finding])
        diag = report.finding_diagnostics["F-EC"]
        # 1 real entrypoint; 1 ghost skipped
        assert diag.entrypoints_checked == 1
        assert diag.ghost_entrypoints_skipped == 1

    def test_diagnostics_nodes_visited_nonzero_for_real_ep(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5, "F-NV")
        analyzer = _make_analyzer(g, csr, [ep])
        report = analyzer.analyze_all([finding])
        diag = report.finding_diagnostics["F-NV"]
        # Visited ep + svc
        assert diag.nodes_visited >= 2

    def test_diagnostics_hard_gaps_in_scope(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)

        # Unresolved call in ep
        cs = _make_call_site(ep_can, "src/api.py", "unknown_fn", 5)
        csr = CallSiteReport()
        csr.add(cs)  # not resolved

        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/iso.py", 5, "F-HG")
        analyzer = _make_analyzer(g, csr, [ep])
        report = analyzer.analyze_all([finding])
        diag = report.finding_diagnostics["F-HG"]
        assert diag.hard_gaps_in_scope >= 1

    def test_diagnostics_target_callables_found_zero(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        # Finding in a file with NO callables
        finding = _make_finding("src/nonexistent.py", 5, "F-TC0")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        report = analyzer.analyze_all([finding])
        diag = report.finding_diagnostics["F-TC0"]
        assert diag.target_callables_found == 0

    def test_diagnostics_target_callables_found_positive(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/svc.py", 5, "F-TCP")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        report = analyzer.analyze_all([finding])
        diag = report.finding_diagnostics["F-TCP"]
        assert diag.target_callables_found >= 1

    def test_finding_diagnostics_serialization_roundtrip(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_entrypoint(ep_id)
        finding = _make_finding("src/svc.py", 5, "F-SER")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        report = analyzer.analyze_all([finding])
        d = report.to_dict()
        # New keys must be present in serialized form
        assert "finding_diagnostics" in d
        assert "ghost_entrypoint_ids" in d
        assert "ambiguous_alias_ids" in d
        # Roundtrip
        restored = ReachabilityReport.from_dict(d)
        assert "F-SER" in restored.finding_diagnostics

    def test_old_serialized_data_loads_without_audit_fields(self):
        """
        Serialized data from C3 (without C3.1 audit fields) must load
        without errors and produce empty defaults.
        """
        old_dict = {
            "analysis_version": "reachability.v2",
            "stats": {},
            "entrypoints": [],
            "attack_paths": [],
            "unresolved_calls": [],
            "finding_meta": {},
        }
        report = ReachabilityReport.from_dict(old_dict)
        assert report.finding_diagnostics == {}
        assert report.ghost_entrypoint_ids == []
        assert report.ambiguous_alias_ids == []

    def test_multiple_findings_each_gets_own_diagnostics(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        ep = _make_entrypoint(ep_id)
        f1 = _make_finding("src/svc.py", 5, "F-A")
        f2 = _make_finding("src/other.py", 5, "F-B")
        analyzer = _make_analyzer(g, CallSiteReport(), [ep])
        report = analyzer.analyze_all([f1, f2])
        assert "F-A" in report.finding_diagnostics
        assert "F-B" in report.finding_diagnostics
        assert report.finding_diagnostics["F-A"].finding_id == "F-A"
        assert report.finding_diagnostics["F-B"].finding_id == "F-B"


# ══════════════════════════════════════════════════════════════════════════════
# 7. Replace assert Guards
# ══════════════════════════════════════════════════════════════════════════════

class TestReplaceAssertGuards:
    """
    Item 7: Production-critical asserts are replaced with RuntimeError raises.
    These must fire regardless of Python's -O optimization flag.
    """

    def test_resolve_node_id_raises_before_ensure_ready(self):
        """
        _resolve_node_id() should raise RuntimeError (not AssertionError) if
        called before _ensure_ready().
        """
        analyzer = ReachabilityAnalyzer(
            KnowledgeGraph(), CallSiteReport(), []
        )
        with pytest.raises(RuntimeError, match="canonical index not ready"):
            analyzer._resolve_node_id("func:src/a.py:foo")

    def test_find_target_callables_auto_initializes(self):
        """
        _find_target_callables() calls _ensure_ready() lazily and does NOT raise
        for an un-initialized analyzer — it initializes on first call.
        """
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        analyzer = ReachabilityAnalyzer(g, CallSiteReport(), [])
        # Before any explicit _ensure_ready() call, should succeed
        result = analyzer._find_target_callables(_make_finding("src/a.py", 5))
        assert isinstance(result, list)

    def test_all_visited_nodes_raises_before_ensure_ready(self):
        analyzer = ReachabilityAnalyzer(
            KnowledgeGraph(), CallSiteReport(), []
        )
        with pytest.raises(RuntimeError, match="all_visited_cache not ready"):
            analyzer._all_visited_nodes()

    def test_no_runtime_error_after_ensure_ready(self):
        """No RuntimeError is raised for valid use after _ensure_ready()."""
        g = KnowledgeGraph()
        _add_func(g, "src/a.py", "foo", 1, 10)
        analyzer = _make_analyzer(g, CallSiteReport(), [])
        analyzer._ensure_ready()
        # These must not raise
        analyzer._resolve_node_id("func:src/a.py:foo")
        analyzer._find_target_callables(_make_finding("src/a.py", 5))
        analyzer._all_visited_nodes()

    def test_error_is_runtime_error_not_assertion_error(self):
        """Guards must use RuntimeError, not AssertionError (survives -O flag)."""
        analyzer = ReachabilityAnalyzer(
            KnowledgeGraph(), CallSiteReport(), []
        )
        try:
            analyzer._resolve_node_id("anything")
            assert False, "Should have raised"
        except RuntimeError:
            pass  # correct
        except AssertionError:
            pytest.fail("Guard must use RuntimeError, not AssertionError")


# ══════════════════════════════════════════════════════════════════════════════
# 8. Cache Global Visited Set
# ══════════════════════════════════════════════════════════════════════════════

class TestCacheGlobalVisitedSet:
    """
    Item 8: _all_visited_cache is built once in _ensure_ready() and
    _all_visited_nodes() returns O(1) cached results.
    """

    def test_all_visited_cache_populated_after_ensure_ready(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        analyzer = _make_analyzer(g, csr, [_make_entrypoint(ep_id)])
        analyzer._ensure_ready()
        assert analyzer._all_visited_cache is not None

    def test_all_visited_cache_matches_manual_union(self):
        """Cached set equals the manual union of all ep BFS caches."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/a.py", "ep", 1, 10)
        svc_id = _add_func(g, "src/svc.py", "svc", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)

        cs = _make_call_site(ep_can, "src/a.py", "svc", 5)
        csr = _build_report_with((cs, CallResolution.resolved(svc_can)))
        analyzer = _make_analyzer(g, csr, [_make_entrypoint(ep_id)])
        analyzer._ensure_ready()

        manual_union: set[str] = set()
        for ep_cache in analyzer._reachability_cache.values():
            manual_union |= set(ep_cache.keys())

        assert analyzer._all_visited_cache == manual_union

    def test_all_visited_nodes_returns_cached_set(self):
        """_all_visited_nodes() returns the same object as _all_visited_cache."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/a.py", "ep", 1, 10, api=True)
        analyzer = _make_analyzer(g, CallSiteReport(), [_make_entrypoint(ep_id)])
        analyzer._ensure_ready()
        assert analyzer._all_visited_nodes() is analyzer._all_visited_cache

    def test_empty_graph_produces_empty_cache(self):
        analyzer = _make_analyzer(KnowledgeGraph(), CallSiteReport(), [])
        analyzer._ensure_ready()
        assert analyzer._all_visited_cache == set()

    def test_multi_entrypoint_union_correct(self):
        """Union covers nodes from all entrypoints' BFS traversals."""
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        svc1_id = _add_func(g, "src/a.py", "svc1", 20, 30)
        svc1_can = _canonical_id("src/a.py", "svc1", 20, 30)

        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep2_can = _canonical_id("src/b.py", "ep2", 1, 10)
        svc2_id = _add_func(g, "src/b.py", "svc2", 20, 30)
        svc2_can = _canonical_id("src/b.py", "svc2", 20, 30)

        cs1 = _make_call_site(ep1_can, "src/a.py", "svc1", 5)
        cs2 = _make_call_site(ep2_can, "src/b.py", "svc2", 5)
        csr = _build_report_with(
            (cs1, CallResolution.resolved(svc1_can)),
            (cs2, CallResolution.resolved(svc2_can)),
        )
        eps = [_make_entrypoint(ep1_id), _make_entrypoint(ep2_id)]
        analyzer = _make_analyzer(g, csr, eps)
        analyzer._ensure_ready()

        cache = analyzer._all_visited_cache
        for expected_id in [ep1_id, svc1_id, ep2_id, svc2_id]:
            assert expected_id in cache
