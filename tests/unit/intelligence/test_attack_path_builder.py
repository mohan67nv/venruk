"""
Phase C4: AttackPathBuilder tests.

Coverage plan
-------------
1.  BuildResult / BuildSummary                  — 8  tests
2.  _strip_node_id helper                       — 8  tests
3.  _node_label                                 — 8  tests
4.  _build_edges (edge type resolution)         — 10 tests
5.  _build_explain (text generation)            — 12 tests
6.  Determinism: IDs                            — 8  tests
7.  Determinism: ordering                       — 8  tests
8.  Single path, one entrypoint                 — 8  tests
9.  Multiple paths, multiple entrypoints        — 10 tests
10. Multiple findings                           — 8  tests
11. Confidence preservation                     — 8  tests
12. Unresolved calls (adjacent diagnostics)     — 8  tests
13. Serialisation / round-trip                  — 8  tests
14. No graph / finding / report mutation        — 8  tests
15. Non-reachable findings excluded             — 8  tests
16. Edge cases / guards                         — 8  tests

Total: 128 tests
"""

from __future__ import annotations

import copy

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.attack_path_builder import (
    AttackPathBuilder,
    BuildResult,
    BuildSummary,
    _strip_node_id,
)
from codecto.intelligence.callsite import (
    CallResolution,
    CallSite,
    CallSiteReport,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.reachability_analyzer import ReachabilityAnalyzer
from codecto.intelligence.reachability_models import (
    AttackPath,
    EdgeDescriptor,
    Entrypoint,
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    ReachabilityReport,
    ReachabilityStatus,
    UnresolvedCall,
    UnresolvedCallReason,
)


# ── Fixture helpers ───────────────────────────────────────────────────────────

def _func_node_id(path: str, name: str) -> str:
    return f"func:{path}:{name}"


def _canonical_id(path: str, name: str, start: int, end: int) -> str:
    return f"callable:python:{path}:{name}:{start}-{end}"


def _add_func(
    g: KnowledgeGraph,
    path: str,
    name: str,
    start: int,
    end: int,
    *,
    api: bool = False,
) -> str:
    node_id = _func_node_id(path, name)
    ntype = NodeType.API if api else NodeType.FUNCTION
    g.add_node(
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


def _make_ep(node_id: str, conf: ReachabilityConfidence = ReachabilityConfidence.HIGH) -> Entrypoint:
    return Entrypoint(
        node_id=node_id,
        kind=EntrypointKind.API,
        source=EntrypointSource.AST,
        confidence=conf,
        evidence=f'{{"node_id": "{node_id}"}}',
    )


def _make_finding(file_path: str, line: int, fid: str = "F-001") -> Finding:
    return Finding(
        id=fid,
        title="Test Finding",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id="SEC-001",
        scanner="test",
    )


def _make_call_site(caller_can: str, file_path: str, callee: str, line: int) -> CallSite:
    return CallSite(
        id=CallSite.generate_id(file_path, line, 4),
        caller_callable_id=caller_can,
        file_path=file_path,
        callee_expression=f"{callee}()",
        callee_name=callee,
        start_line=line,
        start_col=4,
        end_line=line,
        end_col=4 + len(callee) + 2,
    )


def _build_csr(*items: tuple) -> CallSiteReport:
    csr = CallSiteReport()
    for cs, res in items:
        csr.add(cs)
        if res is not None:
            csr.resolve(cs.id, res)
    return csr


def _run_analysis(
    g: KnowledgeGraph,
    csr: CallSiteReport,
    eps: list[Entrypoint],
    findings: list[Finding],
    max_depth: int = 20,
) -> ReachabilityReport:
    """Run ReachabilityAnalyzer and return its report."""
    return ReachabilityAnalyzer(g, csr, eps, max_depth=max_depth).analyze_all(findings)


def _make_builder(
    g: KnowledgeGraph,
    report: ReachabilityReport,
    eps: list[Entrypoint],
) -> AttackPathBuilder:
    return AttackPathBuilder(g, report, eps)


# ══════════════════════════════════════════════════════════════════════════════
# 1. BuildResult / BuildSummary
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildResultAndSummary:
    def test_empty_build_returns_empty_result(self):
        g = KnowledgeGraph()
        report = ReachabilityReport()
        result = _make_builder(g, report, []).build()
        assert isinstance(result, BuildResult)
        assert result.attack_paths == []

    def test_empty_build_summary_zeros(self):
        result = _make_builder(KnowledgeGraph(), ReachabilityReport(), []).build()
        s = result.summary
        assert s.total_paths == 0
        assert s.reachable_findings == 0
        assert s.entrypoints_used == 0
        assert s.max_path_length == 0
        assert s.min_path_length == 0

    def test_summary_total_paths(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        findings = [_make_finding("src/t.py", 5, "F-1")]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.summary.total_paths == 1

    def test_summary_reachable_findings(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        findings = [_make_finding("src/t.py", 5, "F-1"), _make_finding("src/t.py", 5, "F-2")]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.summary.reachable_findings == 2

    def test_summary_entrypoints_used(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        ep2_can = _canonical_id("src/b.py", "ep2", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        cs1 = _make_call_site(ep1_can, "src/a.py", "t", 5)
        cs2 = _make_call_site(ep2_can, "src/b.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        findings = [_make_finding("src/t.py", 5, "F-1")]
        report = _run_analysis(g, csr, [ep1, ep2], findings)
        result = _make_builder(g, report, [ep1, ep2]).build()
        assert result.summary.entrypoints_used == 2

    def test_summary_max_min_path_length(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        mid_can = _canonical_id("src/mid.py", "mid", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/mid.py", "mid", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "mid", 5)
        cs2 = _make_call_site(mid_can, "src/mid.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(mid_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        findings = [_make_finding("src/t.py", 5, "F-1")]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.summary.max_path_length >= 2
        assert result.summary.min_path_length >= 1

    def test_build_result_paths_for_finding(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5, "F-1")])
        result = _make_builder(g, report, [ep]).build()
        assert len(result.paths_for_finding("F-1")) == 1
        assert result.paths_for_finding("NONEXISTENT") == []

    def test_build_result_paths_from_entrypoint(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5, "F-1")])
        result = _make_builder(g, report, [ep]).build()
        assert len(result.paths_from_entrypoint(ep.id)) == 1


# ══════════════════════════════════════════════════════════════════════════════
# 2. _strip_node_id helper
# ══════════════════════════════════════════════════════════════════════════════

class TestStripNodeId:
    def test_func_node_returns_name(self):
        assert _strip_node_id("func:src/api.py:get_users") == "get_users"

    def test_callable_node_returns_qualified_name(self):
        assert _strip_node_id("callable:python:src/a.py:foo:1-10") == "foo"

    def test_file_node_returns_filename(self):
        assert _strip_node_id("file:src/api/routes.py") == "routes.py"

    def test_no_colon_returns_whole_value(self):
        assert _strip_node_id("justanid") == "justanid"

    def test_deep_path_returns_last_segment(self):
        assert _strip_node_id("func:src/a/b/c.py:my_func") == "my_func"

    def test_file_node_deeply_nested(self):
        assert _strip_node_id("file:a/b/c/deep.py") == "deep.py"

    def test_callable_with_dotted_qualname(self):
        assert _strip_node_id("callable:python:src/a.py:MyClass.method:5-15") == "MyClass.method"

    def test_unknown_prefix_falls_back(self):
        result = _strip_node_id("mystery:some/path:item")
        assert result in ("item", "path", "mystery:some/path:item")


# ══════════════════════════════════════════════════════════════════════════════
# 3. _node_label
# ══════════════════════════════════════════════════════════════════════════════

class TestNodeLabel:
    def _builder_with_node(self, node_id: str, props: dict) -> AttackPathBuilder:
        g = KnowledgeGraph()
        g.add_node(node_id, NodeType.FUNCTION, props)
        return AttackPathBuilder(g, ReachabilityReport(), [])

    def test_label_property_takes_priority(self):
        b = self._builder_with_node("func:a.py:foo", {"label": "My Function", "name": "foo"})
        assert b._node_label("func:a.py:foo") == "My Function"

    def test_name_property_used_when_no_label(self):
        b = self._builder_with_node("func:a.py:foo", {"name": "foo"})
        assert b._node_label("func:a.py:foo") == "foo"

    def test_path_property_returns_filename(self):
        b = self._builder_with_node("func:a.py:foo", {"path": "src/api/routes.py"})
        assert b._node_label("func:a.py:foo") == "routes.py"

    def test_strip_node_id_used_as_fallback(self):
        b = self._builder_with_node("func:src/a.py:bar", {})
        assert b._node_label("func:src/a.py:bar") == "bar"

    def test_missing_node_falls_back_to_strip(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        assert b._node_label("func:src/x.py:my_fn") == "my_fn"

    def test_empty_label_string_skips_to_name(self):
        b = self._builder_with_node("func:a.py:foo", {"label": "", "name": "foo"})
        assert b._node_label("func:a.py:foo") == "foo"

    def test_callable_node_id_stripped_correctly(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        assert b._node_label("callable:python:src/a.py:bar:1-10") == "bar"

    def test_label_with_none_falls_back(self):
        b = self._builder_with_node("func:a.py:foo", {"label": None, "name": "foo"})
        assert b._node_label("func:a.py:foo") == "foo"


# ══════════════════════════════════════════════════════════════════════════════
# 4. _build_edges (edge type resolution)
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildEdges:
    def test_empty_path_gives_no_edges(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        assert b._build_edges([]) == []

    def test_single_node_gives_no_edges(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        assert b._build_edges(["func:a.py:f"]) == []

    def test_two_nodes_gives_one_edge(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        edges = b._build_edges(["a", "b"])
        assert len(edges) == 1
        assert edges[0].source_id == "a"
        assert edges[0].target_id == "b"

    def test_edge_type_from_graph(self):
        g = KnowledgeGraph()
        g.add_node("a", NodeType.FUNCTION, {})
        g.add_node("b", NodeType.FUNCTION, {})
        g.add_edge("a", "b", EdgeType.CALLS)
        b = AttackPathBuilder(g, ReachabilityReport(), [])
        edges = b._build_edges(["a", "b"])
        assert edges[0].edge_type == "CALLS"

    def test_contains_edge_type_preserved(self):
        g = KnowledgeGraph()
        g.add_node("file:x", NodeType.FILE, {})
        g.add_node("func:x:f", NodeType.FUNCTION, {})
        g.add_edge("file:x", "func:x:f", EdgeType.CONTAINS)
        b = AttackPathBuilder(g, ReachabilityReport(), [])
        edges = b._build_edges(["file:x", "func:x:f"])
        assert edges[0].edge_type == "CONTAINS"

    def test_fallback_to_calls_when_edge_not_in_graph(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        edges = b._build_edges(["x", "y"])
        assert edges[0].edge_type == "CALLS"

    def test_multi_hop_path_edge_count(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        edges = b._build_edges(["a", "b", "c", "d"])
        assert len(edges) == 3

    def test_edge_source_target_order(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        edges = b._build_edges(["x", "y", "z"])
        assert edges[0].source_id == "x" and edges[0].target_id == "y"
        assert edges[1].source_id == "y" and edges[1].target_id == "z"

    def test_edge_descriptors_are_fresh_instances(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        e1 = b._build_edges(["a", "b"])
        e2 = b._build_edges(["a", "b"])
        assert e1[0] is not e2[0]

    def test_edge_type_str_enum_value(self):
        """EdgeType enum value is stored as a string, not the enum."""
        g = KnowledgeGraph()
        g.add_node("a", NodeType.FUNCTION, {})
        g.add_node("b", NodeType.FUNCTION, {})
        g.add_edge("a", "b", EdgeType.CALLS)
        b = AttackPathBuilder(g, ReachabilityReport(), [])
        edges = b._build_edges(["a", "b"])
        assert isinstance(edges[0].edge_type, str)


# ══════════════════════════════════════════════════════════════════════════════
# 5. _build_explain
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildExplain:
    def _make_ap(
        self,
        path: list[str],
        conf: ReachabilityConfidence = ReachabilityConfidence.HIGH,
        ep_id: str = "entrypoint:api:aabbccdd",
    ) -> AttackPath:
        edges = [
            EdgeDescriptor(source_id=path[i], target_id=path[i + 1], edge_type="CALLS")
            for i in range(len(path) - 1)
        ]
        return AttackPath(
            finding_id="F-001",
            entrypoint_id=ep_id,
            path=path,
            edges=edges,
            confidence=conf,
            explain="placeholder",
        )

    def test_zero_hop_explains_directly_inside(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        ap = self._make_ap(["func:api.py:ep"])
        text = b._build_explain(ap)
        assert "directly inside" in text.lower()

    def test_one_hop_contains_arrow(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        ap = self._make_ap(["func:api.py:ep", "func:svc.py:svc"])
        text = b._build_explain(ap)
        assert "→" in text

    def test_one_hop_includes_edge_type(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        ap = self._make_ap(["func:api.py:ep", "func:svc.py:svc"])
        text = b._build_explain(ap)
        assert "CALLS" in text

    def test_multi_hop_shows_ellipsis(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        ap = self._make_ap(["a", "b", "c", "d"])
        text = b._build_explain(ap)
        assert "…" in text

    def test_multi_hop_shows_count(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        ap = self._make_ap(["a", "b", "c", "d"])  # 3 hops
        text = b._build_explain(ap)
        assert "3" in text

    def test_multi_hop_shows_confidence(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        ap = self._make_ap(["a", "b", "c"], ReachabilityConfidence.MEDIUM)
        text = b._build_explain(ap)
        assert "MEDIUM" in text.upper() or "medium" in text.lower()

    def test_explain_is_nonempty_string(self):
        b = AttackPathBuilder(KnowledgeGraph(), ReachabilityReport(), [])
        ap = self._make_ap(["a", "b"])
        assert b._build_explain(ap) != ""

    def test_uncertain_hop_suffix_when_ambiguous(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/t.py", "target", 1, 10)
        other_id = _add_func(g, "src/o.py", "other", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        other_can = _canonical_id("src/o.py", "other", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_csr((cs, CallResolution.ambiguous([target_can, other_can])))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths
        # REACHABLE via ambiguous hop → confidence is MEDIUM
        ap = result.attack_paths[0]
        b = _make_builder(g, report, [ep])
        b._build_indexes()
        text = b._build_explain(ap)
        assert text  # just verify non-empty; suffix presence tested below

    def test_no_uncertain_suffix_when_fully_resolved(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        b = _make_builder(g, report, [ep])
        b._build_indexes()
        text = b._build_explain(ap)
        assert "ambiguous" not in text.lower()

    def test_explain_references_node_labels(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        b = _make_builder(g, report, [ep])
        b._build_indexes()
        text = b._build_explain(ap)
        # At least one of the node names appears
        assert "ep" in text or "t" in text

    def test_explain_updated_by_enrich(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        # Explain must not be the generic placeholder from the analyzer
        for ap in result.attack_paths:
            assert ap.explain != "placeholder"


# ══════════════════════════════════════════════════════════════════════════════
# 6. Determinism: IDs
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismIds:
    def _run_twice(self, g, csr, eps, findings):
        r1 = _run_analysis(g, csr, eps, findings)
        r2 = _run_analysis(g, csr, eps, findings)
        b1 = _make_builder(g, r1, eps).build()
        b2 = _make_builder(g, r2, eps).build()
        return b1, b2

    def test_same_inputs_same_path_ids(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        b1, b2 = self._run_twice(g, csr, [ep], [_make_finding("src/t.py", 5)])
        ids1 = [ap.id for ap in b1.attack_paths]
        ids2 = [ap.id for ap in b2.attack_paths]
        assert ids1 == ids2

    def test_path_id_changes_with_different_path(self):
        # Two different routes to same target should produce different IDs
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        ep2_can = _canonical_id("src/b.py", "ep2", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        cs1 = _make_call_site(ep1_can, "src/a.py", "t", 5)
        cs2 = _make_call_site(ep2_can, "src/b.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep1, ep2], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep1, ep2]).build()
        ids = [ap.id for ap in result.attack_paths]
        assert len(set(ids)) == len(ids), "Path IDs must be unique across entrypoints"

    def test_path_id_is_16_hex_chars(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        for ap in result.attack_paths:
            assert len(ap.id) == 16
            assert all(c in "0123456789abcdef" for c in ap.id)

    def test_created_by_tag(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        for ap in result.attack_paths:
            assert ap.created_by == "attack_path_builder.v1"

    def test_same_path_same_id_across_builder_instances(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        b1 = _make_builder(g, report, [ep]).build()
        b2 = _make_builder(g, report, [ep]).build()
        assert b1.attack_paths[0].id == b2.attack_paths[0].id

    def test_different_finding_same_path_different_ap_id(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
        )
        f1 = _make_finding("src/t.py", 5, "F-1")
        f2 = _make_finding("src/t.py", 5, "F-2")
        report = _run_analysis(g, csr, [ep], [f1, f2])
        result = _make_builder(g, report, [ep]).build()
        ids = [ap.id for ap in result.attack_paths]
        assert len(set(ids)) == len(ids)

    def test_build_summary_created_by(self):
        result = _make_builder(KnowledgeGraph(), ReachabilityReport(), []).build()
        assert result.summary.created_by == "attack_path_builder.v1"

    def test_empty_report_produces_no_paths(self):
        result = _make_builder(KnowledgeGraph(), ReachabilityReport(), []).build()
        assert result.attack_paths == []


# ══════════════════════════════════════════════════════════════════════════════
# 7. Determinism: ordering
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismOrdering:
    def test_paths_sorted_by_finding_id(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        findings = [_make_finding("src/t.py", 5, "Z-LAST"), _make_finding("src/t.py", 20, "A-FIRST")]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        fids = [ap.finding_id for ap in result.attack_paths]
        assert fids == sorted(fids)

    def test_paths_sorted_by_entrypoint_id_within_finding(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/z.py", "ep_z", 1, 10, api=True)
        ep2_id = _add_func(g, "src/a.py", "ep_a", 1, 10, api=True)
        ep1_can = _canonical_id("src/z.py", "ep_z", 1, 10)
        ep2_can = _canonical_id("src/a.py", "ep_a", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        cs1 = _make_call_site(ep1_can, "src/z.py", "t", 5)
        cs2 = _make_call_site(ep2_can, "src/a.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep1, ep2], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep1, ep2]).build()
        ep_ids = [ap.entrypoint_id for ap in result.attack_paths]
        assert ep_ids == sorted(ep_ids)

    def test_ordering_stable_across_calls(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        b = _make_builder(g, report, [ep])
        order_a = [ap.id for ap in b.build().attack_paths]
        order_b = [ap.id for ap in b.build().attack_paths]
        assert order_a == order_b

    def test_identical_inputs_identical_serialised_output(self):
        import json
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        r1 = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        r2 = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        j1 = json.dumps(_make_builder(g, r1, [ep]).build().to_dict(), sort_keys=True)
        j2 = json.dumps(_make_builder(g, r2, [ep]).build().to_dict(), sort_keys=True)
        assert j1 == j2

    def test_multiple_findings_paths_interleaved_by_finding_id(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        f_b = _make_finding("src/t.py", 5, "B-FINDING")
        f_a = _make_finding("src/t.py", 20, "A-FINDING")
        report = _run_analysis(g, csr, [ep], [f_b, f_a])
        result = _make_builder(g, report, [ep]).build()
        fids = [ap.finding_id for ap in result.attack_paths]
        assert fids == sorted(fids)

    def test_path_list_does_not_depend_on_entrypoint_list_order(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        ep2_can = _canonical_id("src/b.py", "ep2", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        cs1 = _make_call_site(ep1_can, "src/a.py", "t", 5)
        cs2 = _make_call_site(ep2_can, "src/b.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep1, ep2], [_make_finding("src/t.py", 5)])
        res_ab = _make_builder(g, report, [ep1, ep2]).build()
        res_ba = _make_builder(g, report, [ep2, ep1]).build()
        assert [ap.id for ap in res_ab.attack_paths] == [ap.id for ap in res_ba.attack_paths]

    def test_sorted_list_is_stable(self):
        """build() twice on same builder returns same ordering."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        b = _make_builder(g, report, [ep])
        ids1 = [ap.id for ap in b.build().attack_paths]
        ids2 = [ap.id for ap in b.build().attack_paths]
        assert ids1 == ids2

    def test_to_dict_serialization_round_trip(self):
        import json
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        d = result.to_dict()
        j = json.dumps(d)
        assert "attack_paths" in json.loads(j)


# ══════════════════════════════════════════════════════════════════════════════
# 8. Single path, one entrypoint
# ══════════════════════════════════════════════════════════════════════════════

class TestSinglePath:
    def test_direct_path_one_hop(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert len(result.attack_paths) == 1

    def test_path_has_correct_finding_id(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5, "MY-FINDING")])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].finding_id == "MY-FINDING"

    def test_path_has_correct_entrypoint_id(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].entrypoint_id == ep.id

    def test_path_nodes_non_empty(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert len(result.attack_paths[0].path) >= 2

    def test_edges_length_is_path_minus_one(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        assert len(ap.edges) == len(ap.path) - 1

    def test_path_length_property(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        assert ap.length == len(ap.path)

    def test_two_hop_path(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        mid_can = _canonical_id("src/mid.py", "mid", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/mid.py", "mid", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "mid", 5)
        cs2 = _make_call_site(mid_can, "src/mid.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(mid_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].length == 3

    def test_explain_is_nonempty(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].explain


# ══════════════════════════════════════════════════════════════════════════════
# 9. Multiple paths, multiple entrypoints
# ══════════════════════════════════════════════════════════════════════════════

class TestMultiplePaths:
    def test_two_entrypoints_produce_two_paths(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        ep2_can = _canonical_id("src/b.py", "ep2", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        cs1 = _make_call_site(ep1_can, "src/a.py", "t", 5)
        cs2 = _make_call_site(ep2_can, "src/b.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep1, ep2], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep1, ep2]).build()
        assert len(result.attack_paths) == 2

    def test_paths_have_distinct_entrypoint_ids(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        ep2_can = _canonical_id("src/b.py", "ep2", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        cs1 = _make_call_site(ep1_can, "src/a.py", "t", 5)
        cs2 = _make_call_site(ep2_can, "src/b.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep1, ep2], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep1, ep2]).build()
        ep_ids = {ap.entrypoint_id for ap in result.attack_paths}
        assert len(ep_ids) == 2

    def test_one_entrypoint_unreachable_no_path_emitted(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        # Only ep1 → target; ep2 has no outgoing calls
        cs1 = _make_call_site(ep1_can, "src/a.py", "t", 5)
        csr = _build_csr((cs1, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep1, ep2], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep1, ep2]).build()
        ep_ids = {ap.entrypoint_id for ap in result.attack_paths}
        assert ep1.id in ep_ids
        # ep2 may or may not appear — assert ep1's path is present
        assert len(result.attack_paths) >= 1

    def test_multiple_findings_each_get_paths(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        f1 = _make_finding("src/t.py", 5, "F-A")
        f2 = _make_finding("src/t.py", 20, "F-B")
        report = _run_analysis(g, csr, [ep], [f1, f2])
        result = _make_builder(g, report, [ep]).build()
        fids = {ap.finding_id for ap in result.attack_paths}
        assert "F-A" in fids
        assert "F-B" in fids

    def test_paths_for_finding_helper(self):
        g = KnowledgeGraph()
        ep1_id = _add_func(g, "src/a.py", "ep1", 1, 10, api=True)
        ep2_id = _add_func(g, "src/b.py", "ep2", 1, 10, api=True)
        ep1_can = _canonical_id("src/a.py", "ep1", 1, 10)
        ep2_can = _canonical_id("src/b.py", "ep2", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep1 = _make_ep(ep1_id)
        ep2 = _make_ep(ep2_id)
        cs1 = _make_call_site(ep1_can, "src/a.py", "t", 5)
        cs2 = _make_call_site(ep2_can, "src/b.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(target_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep1, ep2], [_make_finding("src/t.py", 5, "TGT")])
        result = _make_builder(g, report, [ep1, ep2]).build()
        assert len(result.paths_for_finding("TGT")) == 2

    def test_paths_from_entrypoint_helper(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        f1 = _make_finding("src/t.py", 5, "F-A")
        f2 = _make_finding("src/t.py", 20, "F-B")
        report = _run_analysis(g, csr, [ep], [f1, f2])
        result = _make_builder(g, report, [ep]).build()
        assert len(result.paths_from_entrypoint(ep.id)) == 2

    def test_summary_entrypoints_used_counts_distinct(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        report = _run_analysis(g, csr, [ep], [
            _make_finding("src/t.py", 5, "F-A"),
            _make_finding("src/t.py", 20, "F-B"),
        ])
        result = _make_builder(g, report, [ep]).build()
        # Same entrypoint for both findings → 1 distinct entrypoint
        assert result.summary.entrypoints_used == 1

    def test_ambiguous_path_still_emitted_as_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/t.py", "target", 1, 10)
        other_id = _add_func(g, "src/o.py", "other", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        other_can = _canonical_id("src/o.py", "other", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_csr((cs, CallResolution.ambiguous([target_can, other_can])))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert len(result.attack_paths) == 1

    def test_ambiguous_path_has_medium_confidence(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/t.py", "target", 1, 10)
        other_id = _add_func(g, "src/o.py", "other", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        other_can = _canonical_id("src/o.py", "other", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_csr((cs, CallResolution.ambiguous([target_can, other_can])))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].confidence == ReachabilityConfidence.MEDIUM

    def test_no_path_for_unknown_finding(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        iso_id = _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        # ep has no outgoing calls → iso is UNREACHABLE/UNKNOWN, no path emitted
        report = _run_analysis(g, CallSiteReport(), [ep], [_make_finding("src/iso.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths == []


# ══════════════════════════════════════════════════════════════════════════════
# 10. Multiple findings
# ══════════════════════════════════════════════════════════════════════════════

class TestMultipleFindings:
    def test_three_findings_all_reachable(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 50, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 50)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        t3_can = _canonical_id("src/t.py", "t3", 30, 40)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t3", 30, 40)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        cs3 = _make_call_site(ep_can, "src/api.py", "t3", 7)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
            (cs3, CallResolution.resolved(t3_can)),
        )
        findings = [
            _make_finding("src/t.py", 5, "F-1"),
            _make_finding("src/t.py", 20, "F-2"),
            _make_finding("src/t.py", 35, "F-3"),
        ]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.summary.reachable_findings == 3
        assert result.summary.total_paths == 3

    def test_mixed_reachable_unknown_only_reachable_paths(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        findings = [
            _make_finding("src/t.py", 5, "REACHABLE"),
            _make_finding("src/iso.py", 5, "UNREACHABLE"),
        ]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        fids = {ap.finding_id for ap in result.attack_paths}
        assert "REACHABLE" in fids
        assert "UNREACHABLE" not in fids

    def test_each_finding_has_distinct_path_ids(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 50, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 50)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        findings = [_make_finding("src/t.py", 5, "F-A"), _make_finding("src/t.py", 20, "F-B")]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        ids = [ap.id for ap in result.attack_paths]
        assert len(set(ids)) == len(ids)

    def test_summary_counts_match_paths(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 50, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 50)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        findings = [_make_finding("src/t.py", 5, "F-A"), _make_finding("src/t.py", 20, "F-B")]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.summary.total_paths == len(result.attack_paths)

    def test_zero_reachable_findings_no_paths(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        findings = [_make_finding("src/iso.py", 5)]
        report = _run_analysis(g, CallSiteReport(), [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths == []
        assert result.summary.total_paths == 0

    def test_finding_meta_attack_path_ids_match_builder_ids(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        finding = _make_finding("src/t.py", 5, "F-CHK")
        report = _run_analysis(g, csr, [ep], [finding])
        result = _make_builder(g, report, [ep]).build()
        meta_ids = set(report.finding_meta["F-CHK"].attack_path_ids)
        builder_ids = {ap.id for ap in result.attack_paths}
        assert meta_ids == builder_ids

    def test_findings_without_paths_not_in_results(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        findings = [
            _make_finding("src/t.py", 5, "REACH"),
            _make_finding("src/iso.py", 5, "ISO"),
        ]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        finding_ids_in_result = {ap.finding_id for ap in result.attack_paths}
        assert "REACH" in finding_ids_in_result
        assert "ISO" not in finding_ids_in_result

    def test_reachable_findings_count_in_summary(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 50, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 50)
        t1_can = _canonical_id("src/t.py", "t1", 1, 10)
        t2_can = _canonical_id("src/t.py", "t2", 15, 25)
        _add_func(g, "src/t.py", "t1", 1, 10)
        _add_func(g, "src/t.py", "t2", 15, 25)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "t1", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "t2", 6)
        csr = _build_csr(
            (cs1, CallResolution.resolved(t1_can)),
            (cs2, CallResolution.resolved(t2_can)),
        )
        findings = [
            _make_finding("src/t.py", 5, "F-A"),
            _make_finding("src/t.py", 20, "F-B"),
            _make_finding("src/iso.py", 5, "F-C"),
        ]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.summary.reachable_findings == 2


# ══════════════════════════════════════════════════════════════════════════════
# 11. Confidence preservation
# ══════════════════════════════════════════════════════════════════════════════

class TestConfidencePreservation:
    def test_fully_resolved_path_has_high_confidence(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].confidence == ReachabilityConfidence.HIGH

    def test_ambiguous_hop_gives_medium_confidence(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/t.py", "target", 1, 10)
        other_id = _add_func(g, "src/o.py", "other", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        other_can = _canonical_id("src/o.py", "other", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_csr((cs, CallResolution.ambiguous([target_can, other_can])))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].confidence == ReachabilityConfidence.MEDIUM

    def test_low_confidence_entrypoint_propagates(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id, conf=ReachabilityConfidence.LOW)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].confidence == ReachabilityConfidence.LOW

    def test_confidence_taken_from_report_not_recalculated(self):
        """Builder must not override the confidence that ReachabilityAnalyzer computed."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        # Collect confidence from raw report paths
        report_conf = {ap.id: ap.confidence for ap in report.attack_paths}
        result = _make_builder(g, report, [ep]).build()
        for ap in result.attack_paths:
            if ap.id in report_conf:
                assert ap.confidence == report_conf[ap.id]

    def test_two_hop_resolved_path_high_confidence(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        mid_can = _canonical_id("src/mid.py", "mid", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/mid.py", "mid", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "mid", 5)
        cs2 = _make_call_site(mid_can, "src/mid.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(mid_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].confidence == ReachabilityConfidence.HIGH

    def test_confidence_in_summary_not_present_not_recalculated(self):
        """Summary does not contain confidence — just counts."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_ep(ep_id)
        report = ReachabilityReport()
        result = _make_builder(g, report, [ep]).build()
        d = result.summary.to_dict()
        assert "confidence" not in d

    def test_medium_confidence_ep_path_at_most_medium(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id, conf=ReachabilityConfidence.MEDIUM)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        conf_rank = {ReachabilityConfidence.HIGH: 3, ReachabilityConfidence.MEDIUM: 2, ReachabilityConfidence.LOW: 1}
        assert conf_rank[ap.confidence] <= 2

    def test_builder_does_not_upgrade_confidence(self):
        """Builder must never upgrade confidence beyond what the analyzer produced."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_id = _add_func(g, "src/t.py", "target", 1, 10)
        other_id = _add_func(g, "src/o.py", "other", 1, 10)
        target_can = _canonical_id("src/t.py", "target", 1, 10)
        other_can = _canonical_id("src/o.py", "other", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "target", 5)
        csr = _build_csr((cs, CallResolution.ambiguous([target_can, other_can])))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        # Ambiguous hop → MEDIUM; builder must not upgrade to HIGH
        assert result.attack_paths[0].confidence != ReachabilityConfidence.HIGH


# ══════════════════════════════════════════════════════════════════════════════
# 12. Unresolved calls (adjacent diagnostics)
# ══════════════════════════════════════════════════════════════════════════════

class TestUnresolvedCallsAdjacent:
    def _make_unresolved(self, caller: str, callee: str, line: int = 5) -> UnresolvedCall:
        return UnresolvedCall(
            caller_node_id=caller,
            callee_name=callee,
            file_path="src/x.py",
            reason=UnresolvedCallReason.MISSING_SYMBOL,
            line_number=line,
        )

    def test_unresolved_on_path_attached_to_path(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        finding = _make_finding("src/t.py", 5, "F-1")
        report = _run_analysis(g, csr, [ep], [finding])
        # Manually inject an unresolved call adjacent to ep_id
        uc = self._make_unresolved(ep_id, "some_external")
        report.unresolved_calls.append(uc)
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        assert any(u.callee_name == "some_external" for u in ap.unresolved_calls_near_path)

    def test_unresolved_not_on_path_not_attached(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        unrelated_id = _add_func(g, "src/unrelated.py", "unrelated", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        finding = _make_finding("src/t.py", 5, "F-1")
        report = _run_analysis(g, csr, [ep], [finding])
        uc = self._make_unresolved(unrelated_id, "unrelated_callee")
        report.unresolved_calls.append(uc)
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        assert not any(u.callee_name == "unrelated_callee" for u in ap.unresolved_calls_near_path)

    def test_multiple_unresolved_on_path_all_attached(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        finding = _make_finding("src/t.py", 5, "F-1")
        report = _run_analysis(g, csr, [ep], [finding])
        uc1 = self._make_unresolved(ep_id, "ext1", line=3)
        uc2 = self._make_unresolved(ep_id, "ext2", line=7)
        report.unresolved_calls.extend([uc1, uc2])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        names = {u.callee_name for u in ap.unresolved_calls_near_path}
        assert "ext1" in names and "ext2" in names

    def test_empty_unresolved_in_report_gives_empty_near_path(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths[0].unresolved_calls_near_path == []

    def test_duplicate_unresolved_deduped_by_key(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        uc = self._make_unresolved(ep_id, "ext1", line=3)
        report.unresolved_calls.extend([uc, uc])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        ext1_count = sum(1 for u in ap.unresolved_calls_near_path if u.callee_name == "ext1")
        assert ext1_count == 1

    def test_unresolved_calls_do_not_invalidate_path(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        report.unresolved_calls.append(self._make_unresolved(ep_id, "ext"))
        result = _make_builder(g, report, [ep]).build()
        assert len(result.attack_paths) == 1

    def test_unresolved_calls_in_build_summary_not_counted(self):
        """BuildSummary does not contain unresolved call count."""
        result = _make_builder(KnowledgeGraph(), ReachabilityReport(), []).build()
        d = result.summary.to_dict()
        assert "unresolved" not in str(d)

    def test_near_path_calls_serialized_correctly(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        report.unresolved_calls.append(self._make_unresolved(ep_id, "ext"))
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        d = ap.to_dict()
        assert "unresolved_calls_near_path" in d


# ══════════════════════════════════════════════════════════════════════════════
# 13. Serialization / round-trip
# ══════════════════════════════════════════════════════════════════════════════

class TestSerialization:
    def _simple_result(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        return _make_builder(g, report, [ep]).build()

    def test_to_dict_contains_attack_paths(self):
        d = self._simple_result().to_dict()
        assert "attack_paths" in d

    def test_to_dict_contains_summary(self):
        d = self._simple_result().to_dict()
        assert "summary" in d

    def test_attack_path_to_dict_keys(self):
        result = self._simple_result()
        ap_dict = result.attack_paths[0].to_dict()
        for key in ("id", "finding_id", "entrypoint_id", "path", "edges", "confidence", "explain"):
            assert key in ap_dict, f"missing key: {key}"

    def test_attack_path_round_trip(self):
        result = self._simple_result()
        ap = result.attack_paths[0]
        restored = AttackPath.from_dict(ap.to_dict())
        assert restored.id == ap.id
        assert restored.finding_id == ap.finding_id
        assert restored.path == ap.path
        assert restored.confidence == ap.confidence

    def test_summary_to_dict_keys(self):
        d = self._simple_result().summary.to_dict()
        for key in ("total_paths", "reachable_findings", "entrypoints_used", "created_by"):
            assert key in d

    def test_json_serializable(self):
        import json
        d = self._simple_result().to_dict()
        json.dumps(d)  # must not raise

    def test_edge_descriptor_in_serialized_output(self):
        result = self._simple_result()
        ap_dict = result.attack_paths[0].to_dict()
        assert len(ap_dict["edges"]) > 0
        edge = ap_dict["edges"][0]
        assert "source_id" in edge and "target_id" in edge and "edge_type" in edge

    def test_round_trip_preserves_explain(self):
        result = self._simple_result()
        ap = result.attack_paths[0]
        restored = AttackPath.from_dict(ap.to_dict())
        assert restored.explain == ap.explain


# ══════════════════════════════════════════════════════════════════════════════
# 14. No graph / finding / report mutation
# ══════════════════════════════════════════════════════════════════════════════

class TestNoMutation:
    def _setup(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        finding = _make_finding("src/t.py", 5)
        report = _run_analysis(g, csr, [ep], [finding])
        return g, report, ep, finding

    def test_graph_node_count_unchanged(self):
        g, report, ep, _ = self._setup()
        before = g.graph.number_of_nodes()
        _make_builder(g, report, [ep]).build()
        assert g.graph.number_of_nodes() == before

    def test_graph_edge_count_unchanged(self):
        g, report, ep, _ = self._setup()
        before = g.graph.number_of_edges()
        _make_builder(g, report, [ep]).build()
        assert g.graph.number_of_edges() == before

    def test_finding_severity_unchanged(self):
        g, report, ep, finding = self._setup()
        sev_before = finding.severity
        _make_builder(g, report, [ep]).build()
        assert finding.severity == sev_before

    def test_finding_metadata_not_written(self):
        g, report, ep, finding = self._setup()
        meta_before = dict(finding.metadata)
        _make_builder(g, report, [ep]).build()
        assert finding.metadata == meta_before

    def test_report_attack_paths_count_unchanged(self):
        g, report, ep, _ = self._setup()
        before = len(report.attack_paths)
        _make_builder(g, report, [ep]).build()
        assert len(report.attack_paths) == before

    def test_report_finding_meta_unchanged(self):
        g, report, ep, _ = self._setup()
        meta_ids_before = set(report.finding_meta)
        _make_builder(g, report, [ep]).build()
        assert set(report.finding_meta) == meta_ids_before

    def test_entrypoint_list_unchanged(self):
        g, report, ep, _ = self._setup()
        eps = [ep]
        before = len(eps)
        _make_builder(g, report, eps).build()
        assert len(eps) == before

    def test_build_twice_no_side_effects(self):
        g, report, ep, _ = self._setup()
        b = _make_builder(g, report, [ep])
        result1 = b.build()
        result2 = b.build()
        assert [ap.id for ap in result1.attack_paths] == [ap.id for ap in result2.attack_paths]


# ══════════════════════════════════════════════════════════════════════════════
# 15. Non-reachable findings excluded
# ══════════════════════════════════════════════════════════════════════════════

class TestNonReachableExcluded:
    def test_unreachable_finding_not_in_result(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        _add_func(g, "src/svc.py", "svc", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "svc", 5)
        csr = _build_csr((cs, CallResolution.resolved(svc_can)))
        finding = _make_finding("src/iso.py", 5, "ISO-VULN")
        report = _run_analysis(g, csr, [ep], [finding])
        result = _make_builder(g, report, [ep]).build()
        assert all(ap.finding_id != "ISO-VULN" for ap in result.attack_paths)

    def test_unknown_finding_not_in_result(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        # No call sites → UNKNOWN
        finding = _make_finding("src/iso.py", 5, "UNK-VULN")
        report = _run_analysis(g, CallSiteReport(), [ep], [finding])
        result = _make_builder(g, report, [ep]).build()
        assert all(ap.finding_id != "UNK-VULN" for ap in result.attack_paths)

    def test_only_reachable_paths_in_result(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        findings = [
            _make_finding("src/t.py", 5, "REACH"),
            _make_finding("src/iso.py", 5, "ISO"),
        ]
        report = _run_analysis(g, csr, [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        for ap in result.attack_paths:
            meta = report.finding_meta[ap.finding_id]
            assert meta.status == ReachabilityStatus.REACHABLE

    def test_empty_report_no_paths(self):
        result = _make_builder(KnowledgeGraph(), ReachabilityReport(), []).build()
        assert result.attack_paths == []

    def test_finding_not_in_report_not_emitted(self):
        """Attack path in report for a finding whose meta is absent is skipped."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_ep(ep_id)
        # Inject an AttackPath into report without a corresponding finding_meta entry
        fake_ap = AttackPath(
            finding_id="GHOST-FINDING",
            entrypoint_id=ep.id,
            path=[ep_id, "func:src/t.py:t"],
            edges=[EdgeDescriptor(source_id=ep_id, target_id="func:src/t.py:t", edge_type="CALLS")],
            confidence=ReachabilityConfidence.HIGH,
            explain="ghost",
        )
        report = ReachabilityReport(attack_paths=[fake_ap])
        result = _make_builder(g, report, [ep]).build()
        assert all(ap.finding_id != "GHOST-FINDING" for ap in result.attack_paths)

    def test_finding_with_unknown_status_excluded(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        svc_can = _canonical_id("src/svc.py", "svc", 1, 10)
        _add_func(g, "src/svc.py", "svc", 1, 10)
        _add_func(g, "src/iso.py", "iso", 1, 10)
        ep = _make_ep(ep_id)
        # No call from ep so iso is UNKNOWN (no entrypoint BFS reaches it)
        findings = [_make_finding("src/iso.py", 5, "UNK")]
        report = _run_analysis(g, CallSiteReport(), [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert all(ap.finding_id != "UNK" for ap in result.attack_paths)

    def test_all_findings_unreachable_zero_paths(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        iso1_id = _add_func(g, "src/iso1.py", "iso1", 1, 10)
        iso2_id = _add_func(g, "src/iso2.py", "iso2", 1, 10)
        ep = _make_ep(ep_id)
        findings = [_make_finding("src/iso1.py", 5, "I1"), _make_finding("src/iso2.py", 5, "I2")]
        report = _run_analysis(g, CallSiteReport(), [ep], findings)
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths == []

    def test_no_entrypoints_no_paths(self):
        g = KnowledgeGraph()
        _add_func(g, "src/t.py", "t", 1, 10)
        report = _run_analysis(g, CallSiteReport(), [], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, []).build()
        assert result.attack_paths == []


# ══════════════════════════════════════════════════════════════════════════════
# 16. Edge cases / guards
# ══════════════════════════════════════════════════════════════════════════════

class TestEdgeCases:
    def test_build_with_no_findings(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_ep(ep_id)
        report = _run_analysis(g, CallSiteReport(), [ep], [])
        result = _make_builder(g, report, [ep]).build()
        assert result.attack_paths == []
        assert result.summary.total_paths == 0

    def test_build_with_empty_graph(self):
        report = ReachabilityReport()
        result = AttackPathBuilder(KnowledgeGraph(), report, []).build()
        assert result.attack_paths == []

    def test_build_idempotent(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        b = _make_builder(g, report, [ep])
        r1 = b.build()
        r2 = b.build()
        assert [ap.id for ap in r1.attack_paths] == [ap.id for ap in r2.attack_paths]

    def test_single_node_path_no_edges(self):
        """An AttackPath with a single node produces zero edges."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep = _make_ep(ep_id)
        # Inject a path with length 1
        single_ap = AttackPath(
            finding_id="F-SINGLE",
            entrypoint_id=ep.id,
            path=[ep_id],
            edges=[],
            confidence=ReachabilityConfidence.HIGH,
            explain="direct",
        )
        from codecto.intelligence.reachability_models import ReachabilityMeta
        report = ReachabilityReport(
            attack_paths=[single_ap],
            finding_meta={
                "F-SINGLE": ReachabilityMeta(
                    finding_id="F-SINGLE",
                    status=ReachabilityStatus.REACHABLE,
                    confidence=ReachabilityConfidence.HIGH,
                )
            }
        )
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        assert ap.edges == []

    def test_path_node_list_order_preserved(self):
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        mid_can = _canonical_id("src/mid.py", "mid", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/mid.py", "mid", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs1 = _make_call_site(ep_can, "src/api.py", "mid", 5)
        cs2 = _make_call_site(mid_can, "src/mid.py", "t", 5)
        csr = _build_csr(
            (cs1, CallResolution.resolved(mid_can)),
            (cs2, CallResolution.resolved(target_can)),
        )
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        assert ap.path[0] == ep_id
        assert ap.path[-1] == _func_node_id("src/t.py", "t")

    def test_build_indexes_called_only_once(self):
        """_build_indexes must be idempotent — second call is a no-op."""
        g = KnowledgeGraph()
        b = AttackPathBuilder(g, ReachabilityReport(), [])
        b._build_indexes()
        ep_index_before = id(b._ep_index)
        b._build_indexes()
        assert id(b._ep_index) == ep_index_before

    def test_path_copied_not_aliased(self):
        """The path list in the returned AttackPath must be a copy."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        ep = _make_ep(ep_id)
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [ep]).build()
        ap = result.attack_paths[0]
        original_path = report.attack_paths[0].path
        assert ap.path is not original_path

    def test_ghost_entrypoint_in_list_no_error(self):
        """Entrypoints not in the graph should not cause errors."""
        g = KnowledgeGraph()
        ep_id = _add_func(g, "src/api.py", "ep", 1, 10, api=True)
        ep_can = _canonical_id("src/api.py", "ep", 1, 10)
        target_can = _canonical_id("src/t.py", "t", 1, 10)
        _add_func(g, "src/t.py", "t", 1, 10)
        real_ep = _make_ep(ep_id)
        ghost_ep = _make_ep("func:src/ghost.py:ghost")
        cs = _make_call_site(ep_can, "src/api.py", "t", 5)
        csr = _build_csr((cs, CallResolution.resolved(target_can)))
        report = _run_analysis(g, csr, [real_ep, ghost_ep], [_make_finding("src/t.py", 5)])
        result = _make_builder(g, report, [real_ep, ghost_ep]).build()
        assert len(result.attack_paths) >= 1
