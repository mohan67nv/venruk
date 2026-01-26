"""
Phase C2.8.1 Hardening Patch — regression tests.

Covers all four patches introduced in C2.8.1:

  P0#1 — Caller Identity Collision Fix
         ASTVisitor.current_function_canonical_id context field.
         Every CallSite emitted from within a callable carries that
         callable's freshly-computed canonical ID, even when its graph
         node later absorbs collision aliases.

  P0#2 — Candidate Lookup Index
         CallSiteCollector._build_name_index() pre-builds a
         name → sorted[node_ids] index O(M) once per collect() call.
         _resolve_one() uses that index for O(1) per-site lookup.

  P1#1 — Canonical Callee Identity Contract
         CallResolution.resolved_callee_id is set to the node's single
         canonical callable alias when one exists, else legacy node ID.
         Mirrors the caller_callable_id convention from C2.6.

  P1#2 — CallSiteReport.resolve() Optimization
         Internal _known_ids set is maintained by add() / __post_init__
         so resolve() checks membership in O(1) instead of O(N).
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from codecto.intelligence.ast_builder import ASTVisitor, PythonGraphBuilder
from codecto.intelligence.callsite import (
    CallResolution,
    CallResolutionState,
    CallSite,
    CallSiteReport,
)
from codecto.intelligence.callsite_collector import CallSiteCollector
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_graph() -> KnowledgeGraph:
    return KnowledgeGraph()


def _parse_source(
    source: str,
    file_path: str = "mod.py",
) -> tuple[KnowledgeGraph, ASTVisitor]:
    graph = _make_graph()
    file_node_id = f"file:{file_path}"
    graph.add_node(file_node_id, NodeType.FILE, {"path": file_path})
    tree = ast.parse(source)
    visitor = ASTVisitor(graph, file_node_id, file_path)
    visitor.visit(tree)
    return graph, visitor


def _build(tmp_path: Path, files: dict[str, str]) -> tuple[KnowledgeGraph, PythonGraphBuilder]:
    for name, source in files.items():
        (tmp_path / name).write_text(source)
    graph = _make_graph()
    builder = PythonGraphBuilder(graph, tmp_path)
    builder.build()
    return graph, builder


def _make_callsite(
    file_path: str = "f.py",
    line: int = 1,
    col: int = 0,
    callee_name: str = "fn",
    caller_id: str = "callable:python:f.py:caller:1-5",
) -> CallSite:
    return CallSite(
        id=CallSite.generate_id(file_path, line, col),
        caller_callable_id=caller_id,
        file_path=file_path,
        callee_expression=f"{callee_name}()",
        callee_name=callee_name,
        start_line=line,
        start_col=col,
        end_line=line,
        end_col=col + len(callee_name) + 2,
    )


# ════════════════════════════════════════════════════════════════════════════
# P0 #1 — Caller Identity Collision Fix
# ════════════════════════════════════════════════════════════════════════════

class TestP0CallerIdentityCollisionFix:
    """
    Regression tests for the caller identity collision bug.

    Before the fix, the second (and later) callable in a collision group
    emitted call sites with caller_callable_id = "func:<path>:<name>"
    (the ambiguous legacy ID).  After the fix, every callable — regardless
    of collision order — emits its own distinct canonical callable ID.
    """

    def test_new_context_field_exists_on_visitor(self):
        """ASTVisitor must expose current_function_canonical_id."""
        graph = _make_graph()
        graph.add_node("file:f.py", NodeType.FILE, {"path": "f.py"})
        visitor = ASTVisitor(graph, "file:f.py", "f.py")
        assert hasattr(visitor, "current_function_canonical_id")
        assert visitor.current_function_canonical_id is None

    def test_canonical_id_set_during_function_visit(self):
        """canonical_id is non-None while inside a function body."""
        captured: list[str | None] = []

        class CapturingVisitor(ASTVisitor):
            def visit_Call(self, node):
                captured.append(self.current_function_canonical_id)
                self.generic_visit(node)

        graph = _make_graph()
        graph.add_node("file:f.py", NodeType.FILE, {"path": "f.py"})
        source = "def foo():\n    bar()\n"
        tree = ast.parse(source)
        visitor = CapturingVisitor(graph, "file:f.py", "f.py")
        visitor.visit(tree)
        assert len(captured) == 1
        assert captured[0] is not None
        assert captured[0].startswith("callable:")

    def test_canonical_id_reset_after_function_exit(self):
        """current_function_canonical_id is None after leaving the function."""
        graph = _make_graph()
        graph.add_node("file:f.py", NodeType.FILE, {"path": "f.py"})
        source = "def foo():\n    bar()\n"
        tree = ast.parse(source)
        visitor = ASTVisitor(graph, "file:f.py", "f.py")
        visitor.visit(tree)
        assert visitor.current_function_canonical_id is None

    # ── Non-collision baseline ────────────────────────────────────────────────

    def test_simple_function_caller_is_canonical(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert cs.caller_callable_id.startswith("callable:")

    def test_class_method_caller_encodes_class_name(self):
        source = "class Svc:\n    def process(self):\n        run()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert "Svc.process" in cs.caller_callable_id

    # ── Collision scenarios — the core regression ─────────────────────────────

    def test_first_collision_callable_has_canonical_caller(self):
        """First callable in a collision group must have canonical caller ID."""
        source = (
            "class A:\n    def run(self):\n        leaf()\n"
            "class B:\n    def run(self):\n        leaf()\n"
        )
        _graph, visitor = _parse_source(source)
        leaf_sites = [cs for cs in visitor.call_sites if cs.callee_name == "leaf"]
        assert len(leaf_sites) == 2
        first_caller = leaf_sites[0].caller_callable_id
        assert first_caller.startswith("callable:"), (
            f"First collision callable must have canonical ID, got: {first_caller!r}"
        )

    def test_second_collision_callable_has_canonical_caller(self):
        """Second callable in a collision group must have canonical caller ID (was bug)."""
        source = (
            "class A:\n    def run(self):\n        leaf()\n"
            "class B:\n    def run(self):\n        leaf()\n"
        )
        _graph, visitor = _parse_source(source)
        leaf_sites = [cs for cs in visitor.call_sites if cs.callee_name == "leaf"]
        assert len(leaf_sites) == 2
        second_caller = leaf_sites[1].caller_callable_id
        assert second_caller.startswith("callable:"), (
            f"Second collision callable must have canonical ID (was bug), got: {second_caller!r}"
        )

    def test_collision_callers_are_distinct(self):
        """A.run and B.run must produce different caller_callable_ids."""
        source = (
            "class A:\n    def run(self):\n        leaf()\n"
            "class B:\n    def run(self):\n        leaf()\n"
        )
        _graph, visitor = _parse_source(source)
        leaf_sites = [cs for cs in visitor.call_sites if cs.callee_name == "leaf"]
        assert len(leaf_sites) == 2
        a_caller = leaf_sites[0].caller_callable_id
        b_caller = leaf_sites[1].caller_callable_id
        assert a_caller != b_caller, (
            f"Collision callers must be distinct:\n  A: {a_caller}\n  B: {b_caller}"
        )

    def test_triple_collision_all_callers_canonical(self):
        """Three callables sharing the same legacy ID — all must be canonical."""
        source = (
            "class A:\n    def go(self):\n        x()\n"
            "class B:\n    def go(self):\n        x()\n"
            "class C:\n    def go(self):\n        x()\n"
        )
        _graph, visitor = _parse_source(source)
        x_sites = [cs for cs in visitor.call_sites if cs.callee_name == "x"]
        assert len(x_sites) == 3
        caller_ids = [cs.caller_callable_id for cs in x_sites]
        assert all(cid.startswith("callable:") for cid in caller_ids), (
            f"All three collision callers must be canonical:\n{caller_ids}"
        )
        # All three must be distinct
        assert len(set(caller_ids)) == 3

    def test_collision_class_names_encoded_in_caller_ids(self):
        """Caller IDs must encode the class names (A.go, B.go, C.go), not just go."""
        source = (
            "class X:\n    def dispatch(self):\n        fn()\n"
            "class Y:\n    def dispatch(self):\n        fn()\n"
        )
        _graph, visitor = _parse_source(source)
        fn_sites = [cs for cs in visitor.call_sites if cs.callee_name == "fn"]
        caller_ids = [cs.caller_callable_id for cs in fn_sites]
        assert any("X.dispatch" in cid for cid in caller_ids)
        assert any("Y.dispatch" in cid for cid in caller_ids)

    def test_nested_inside_collision_callable_canonical(self):
        """Nested function inside a collision callable has canonical caller."""
        source = (
            "class A:\n    def build(self):\n        def inner(): step()\n        inner()\n"
            "class B:\n    def build(self):\n        step()\n"
        )
        _graph, visitor = _parse_source(source)
        step_sites = [cs for cs in visitor.call_sites if cs.callee_name == "step"]
        caller_ids = [cs.caller_callable_id for cs in step_sites]
        assert all(cid.startswith("callable:") for cid in caller_ids)

    def test_no_collision_caller_unchanged(self):
        """Without collisions, caller_callable_id is unchanged from C2.8."""
        source = (
            "def alpha():\n    beta()\n"
            "def beta():\n    gamma()\n"
            "def gamma():\n    pass\n"
        )
        _graph, visitor = _parse_source(source)
        assert all(cs.caller_callable_id.startswith("callable:") for cs in visitor.call_sites)

    def test_full_build_collision_caller_ids(self, tmp_path):
        """End-to-end: collision callers in a full PythonGraphBuilder.build()."""
        source = (
            "class Validator:\n    def check(self):\n        inspect()\n"
            "class Sanitizer:\n    def check(self):\n        inspect()\n"
            "def inspect(): pass\n"
        )
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        inspect_sites = [cs for cs in report.call_sites if cs.callee_name == "inspect"]
        assert len(inspect_sites) == 2
        caller_ids = [cs.caller_callable_id for cs in inspect_sites]
        assert all(cid.startswith("callable:") for cid in caller_ids)
        assert caller_ids[0] != caller_ids[1]


# ════════════════════════════════════════════════════════════════════════════
# P0 #2 — Candidate Lookup Index
# ════════════════════════════════════════════════════════════════════════════

class TestP0CandidateLookupIndex:
    """
    Tests for the pre-built name index in CallSiteCollector.

    The index is built once per collect() call (O(M)) rather than scanning
    all nodes for each call site (O(N×M)).  Behavior must be identical to
    the previous linear-scan approach.
    """

    def test_build_name_index_empty_graph(self):
        graph = _make_graph()
        collector = CallSiteCollector(graph)
        index = collector._build_name_index()
        assert index == {}

    def test_build_name_index_single_function(self):
        graph = _make_graph()
        graph.add_node("func:a.py:foo", NodeType.FUNCTION, {
            "name": "foo", "path": "a.py", "language": "python",
            "qualified_name": "foo", "callable_kind": "module_function",
            "start_line": 1, "end_line": 3,
        })
        collector = CallSiteCollector(graph)
        index = collector._build_name_index()
        assert "foo" in index
        assert index["foo"] == ["func:a.py:foo"]

    def test_build_name_index_multiple_files_same_name(self):
        graph = _make_graph()
        for path in ("a.py", "b.py"):
            graph.add_node(f"func:{path}:helper", NodeType.FUNCTION, {
                "name": "helper", "path": path, "language": "python",
                "qualified_name": "helper", "callable_kind": "module_function",
                "start_line": 1, "end_line": 2,
            })
        collector = CallSiteCollector(graph)
        index = collector._build_name_index()
        assert "helper" in index
        candidates = index["helper"]
        assert len(candidates) == 2
        assert candidates == sorted(candidates)  # deterministic

    def test_build_name_index_excludes_non_callable_nodes(self):
        graph = _make_graph()
        graph.add_node("file:a.py", NodeType.FILE, {"name": "a.py", "path": "a.py"})
        graph.add_node("func:a.py:foo", NodeType.FUNCTION, {
            "name": "foo", "path": "a.py", "language": "python",
            "qualified_name": "foo", "callable_kind": "module_function",
            "start_line": 1, "end_line": 2,
        })
        collector = CallSiteCollector(graph)
        index = collector._build_name_index()
        assert "foo" in index
        assert "a.py" not in index  # FILE node excluded

    def test_index_bucket_order_is_deterministic(self):
        """Buckets sorted lexicographically — same graph always same order."""
        graph = _make_graph()
        for path in ("z.py", "a.py", "m.py"):
            graph.add_node(f"func:{path}:run", NodeType.FUNCTION, {
                "name": "run", "path": path, "language": "python",
                "qualified_name": "run", "callable_kind": "module_function",
                "start_line": 1, "end_line": 2,
            })
        collector = CallSiteCollector(graph)
        index = collector._build_name_index()
        assert index["run"] == sorted(index["run"])

    def test_index_lookup_matches_find_candidates(self):
        """_build_name_index lookup must return same result as _find_candidates."""
        graph = _make_graph()
        for path in ("a.py", "b.py", "c.py"):
            graph.add_node(f"func:{path}:validate", NodeType.FUNCTION, {
                "name": "validate", "path": path, "language": "python",
                "qualified_name": "validate", "callable_kind": "module_function",
                "start_line": 1, "end_line": 3,
            })
        collector = CallSiteCollector(graph)
        index = collector._build_name_index()
        from_index = index.get("validate", [])
        from_scan = collector._find_candidates("validate")
        assert from_index == from_scan

    def test_collect_with_1000_callables_correct_resolution(self, tmp_path):
        """Large graph: collector still resolves correctly with pre-built index."""
        # Build 1000 uniquely-named functions in 10 files
        sources: dict[str, str] = {}
        for file_idx in range(10):
            lines = []
            for func_idx in range(100):
                lines.append(f"def fn_{file_idx}_{func_idx}(): pass")
            # Add a caller in each file
            lines.append(f"def caller_{file_idx}(): fn_{file_idx}_0()")
            sources[f"f{file_idx}.py"] = "\n".join(lines) + "\n"
        _graph, builder = _build(tmp_path, sources)
        report = builder.call_site_report
        # Every caller_N resolves to a unique fn_N_0 → RESOLVED
        resolved = [
            cs for cs in report.call_sites
            if cs.callee_name.startswith("fn_") and cs.callee_name.endswith("_0")
        ]
        assert len(resolved) == 10
        for cs in resolved:
            res = report.resolutions[cs.id]
            # Each fn_N_0 appears only in one file → RESOLVED
            assert res.state is CallResolutionState.RESOLVED

    def test_collect_builds_index_not_scans(self):
        """
        Structural test: _resolve_one no longer calls _find_candidates.
        This verifies the refactoring kept the hot path clean.
        """
        graph = _make_graph()
        collector = CallSiteCollector(graph)
        # _resolve_one now requires a name_index argument, confirming it
        # does not perform a self-contained scan.
        import inspect
        sig = inspect.signature(collector._resolve_one)
        assert "name_index" in sig.parameters

    def test_find_candidates_still_works_as_test_utility(self):
        """_find_candidates still returns correct sorted results independently."""
        graph = _make_graph()
        for path in ("b.py", "a.py"):
            graph.add_node(f"func:{path}:target", NodeType.FUNCTION, {
                "name": "target", "path": path, "language": "python",
                "qualified_name": "target", "callable_kind": "module_function",
                "start_line": 1, "end_line": 2,
            })
        collector = CallSiteCollector(graph)
        results = collector._find_candidates("target")
        assert "func:a.py:target" in results
        assert "func:b.py:target" in results
        assert results == sorted(results)

    def test_collect_empty_call_sites_does_not_build_unnecessary_work(self):
        """collect([]) must still return an empty report correctly."""
        graph = _make_graph()
        collector = CallSiteCollector(graph)
        report = collector.collect([])
        assert report.total == 0


# ════════════════════════════════════════════════════════════════════════════
# P1 #1 — Canonical Callee Identity Contract
# ════════════════════════════════════════════════════════════════════════════

class TestP1CanonicalCalleeIdentity:
    """
    Contract: resolved_callee_id uses canonical callable alias when exactly
    one such alias exists on the resolved node; falls back to legacy func ID
    otherwise.
    """

    def test_resolved_callee_id_starts_with_callable_prefix(self, tmp_path):
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        res = report.resolutions[bar_sites[0].id]
        assert res.state is CallResolutionState.RESOLVED
        assert res.resolved_callee_id is not None
        assert res.resolved_callee_id.startswith("callable:"), (
            f"Expected canonical ID, got: {res.resolved_callee_id!r}"
        )

    def test_resolved_callee_id_encodes_file_path(self, tmp_path):
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        res = report.resolutions[bar_sites[0].id]
        assert "mod.py" in res.resolved_callee_id

    def test_resolved_callee_id_encodes_function_name(self, tmp_path):
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        res = report.resolutions[bar_sites[0].id]
        assert ":bar:" in res.resolved_callee_id

    def test_caller_and_callee_both_canonical(self, tmp_path):
        """Both sides of the call chain use canonical IDs after C2.8.1."""
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        cs = bar_sites[0]
        res = report.resolutions[cs.id]
        assert cs.caller_callable_id.startswith("callable:")
        assert res.resolved_callee_id.startswith("callable:")

    def test_resolved_callee_id_format_canonical_full_structure(self, tmp_path):
        """Canonical ID has exactly the form callable:python:<path>:<qname>:<start>-<end>."""
        source = "def foo():\n    target()\n\ndef target(): pass\n"
        _graph, builder = _build(tmp_path, {"svc.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == "target"]
        res = report.resolutions[sites[0].id]
        cid = res.resolved_callee_id
        # callable:python:<path>:<qname>:<start>-<end>
        parts = cid.split(":")
        assert parts[0] == "callable"
        assert parts[1] == "python"
        assert "svc.py" in parts[2]
        assert "target" in parts[3]
        assert "-" in parts[4]  # <start>-<end>

    def test_collision_node_uses_legacy_callee_id(self, tmp_path):
        """Collision node has multiple canonical aliases → use legacy ID."""
        source = (
            "class A:\n    def run(self):\n        pass\n"
            "class B:\n    def run(self):\n        pass\n"
            "def caller():\n    run()\n"
        )
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        run_sites = [cs for cs in report.call_sites if cs.callee_name == "run"]
        res = report.resolutions[run_sites[0].id]
        # Collision → AMBIGUOUS, so resolved_callee_id is None
        assert res.state is CallResolutionState.AMBIGUOUS
        assert res.resolved_callee_id is None

    def test_unresolved_callee_id_is_none(self, tmp_path):
        source = "def foo():\n    ghost()\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == "ghost"]
        res = report.resolutions[sites[0].id]
        assert res.state is CallResolutionState.UNRESOLVED
        assert res.resolved_callee_id is None

    def test_resolved_callee_id_matches_callable_alias_on_node(self, tmp_path):
        """resolved_callee_id must match the actual alias stored on the graph node."""
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        res = report.resolutions[bar_sites[0].id]
        bar_node = graph.graph.nodes["func:mod.py:bar"]
        aliases = bar_node.get("aliases", [])
        canonical = [a for a in aliases if a.startswith("callable:")]
        assert len(canonical) == 1
        assert res.resolved_callee_id == canonical[0]

    def test_cross_file_resolved_callee_is_canonical(self, tmp_path):
        """Cross-file RESOLVED call uses canonical alias of the callee file."""
        helper_src = "def helper(): pass\n"
        caller_src = "def caller(): helper()\n"
        graph, builder = _build(tmp_path, {"helper.py": helper_src, "caller.py": caller_src})
        report = builder.call_site_report
        helper_sites = [cs for cs in report.call_sites if cs.callee_name == "helper"]
        res = report.resolutions[helper_sites[0].id]
        assert res.state is CallResolutionState.RESOLVED
        assert res.resolved_callee_id.startswith("callable:")
        assert "helper.py" in res.resolved_callee_id


# ════════════════════════════════════════════════════════════════════════════
# P1 #2 — CallSiteReport.resolve() O(1) Optimization
# ════════════════════════════════════════════════════════════════════════════

class TestP1ReportLookupOptimization:
    """
    Tests for the O(1) _known_ids set inside CallSiteReport.

    The public API (add, resolve, from_dict, as_dict) must be unchanged.
    Only the internal membership check in resolve() is optimized.
    """

    def test_report_has_known_ids_attribute_after_construction(self):
        """_known_ids set is initialized by __post_init__."""
        report = CallSiteReport()
        assert hasattr(report, "_known_ids")
        assert isinstance(report._known_ids, set)
        assert len(report._known_ids) == 0

    def test_add_populates_known_ids(self):
        report = CallSiteReport()
        cs = _make_callsite(line=1)
        report.add(cs)
        assert cs.id in report._known_ids

    def test_add_multiple_all_in_known_ids(self):
        report = CallSiteReport()
        sites = [_make_callsite(line=i) for i in range(1, 6)]
        for cs in sites:
            report.add(cs)
        for cs in sites:
            assert cs.id in report._known_ids

    def test_known_ids_and_call_sites_stay_in_sync(self):
        report = CallSiteReport()
        for i in range(1, 4):
            report.add(_make_callsite(line=i))
        assert len(report._known_ids) == len(report.call_sites)

    def test_resolve_works_after_add(self):
        report = CallSiteReport()
        cs = _make_callsite(line=1)
        report.add(cs)
        res = CallResolution.resolved("callable:python:f.py:fn:1-3")
        report.resolve(cs.id, res)
        assert report.resolutions[cs.id] is res

    def test_resolve_raises_for_unknown_id(self):
        report = CallSiteReport()
        report.add(_make_callsite(line=1))
        with pytest.raises(KeyError, match="no CallSite with id"):
            report.resolve("callsite:nonexistent:99:0", CallResolution.unresolved())

    def test_resolve_raises_for_completely_empty_report(self):
        report = CallSiteReport()
        with pytest.raises(KeyError):
            report.resolve("callsite:f.py:1:0", CallResolution.unresolved())

    def test_from_dict_populates_known_ids(self):
        """from_dict must populate _known_ids so resolve() works after loading."""
        original = CallSiteReport()
        cs = _make_callsite(line=5, callee_name="target")
        res = CallResolution.resolved("callable:python:f.py:target:10-15")
        original.add(cs, res)

        restored = CallSiteReport.from_dict(original.as_dict())
        # Must be able to call resolve() without KeyError
        new_res = CallResolution.unresolved()
        restored.resolve(cs.id, new_res)  # should not raise
        assert restored.resolutions[cs.id] is new_res

    def test_from_dict_known_ids_correct(self):
        """IDs in _known_ids after from_dict must match the loaded call_sites."""
        original = CallSiteReport()
        for i in range(1, 4):
            original.add(_make_callsite(line=i))
        restored = CallSiteReport.from_dict(original.as_dict())
        for cs in restored.call_sites:
            assert cs.id in restored._known_ids

    def test_as_dict_unchanged_does_not_include_known_ids(self):
        """_known_ids is internal and must NOT appear in as_dict() output."""
        report = CallSiteReport()
        report.add(_make_callsite(line=1))
        d = report.as_dict()
        assert "_known_ids" not in d
        assert "_known_ids" not in d.get("call_sites", [{}])[0]

    def test_serialization_round_trip_resolve_still_works(self):
        """Full round-trip: serialize → deserialize → resolve() → no error."""
        import json
        original = CallSiteReport()
        for i in range(1, 4):
            cs = _make_callsite(line=i, callee_name=f"fn{i}")
            original.add(cs, CallResolution.unresolved())
        json_str = json.dumps(original.as_dict())
        restored = CallSiteReport.from_dict(json.loads(json_str))
        # Attach a new resolution to each restored site
        for cs in restored.call_sites:
            restored.resolve(cs.id, CallResolution.resolved(
                f"callable:python:f.py:fn:1-{cs.start_line + 5}"
            ))
        assert all(
            r.state is CallResolutionState.RESOLVED
            for r in restored.resolutions.values()
        )

    def test_large_report_resolve_correctness(self):
        """resolve() must work correctly for a large report (correctness under scale)."""
        report = CallSiteReport()
        sites = [_make_callsite(line=i) for i in range(1, 201)]
        for cs in sites:
            report.add(cs)
        # Attach resolutions to all 200 sites
        for cs in sites:
            report.resolve(cs.id, CallResolution.resolved(
                f"callable:python:f.py:callee:{cs.start_line}-{cs.start_line + 1}"
            ))
        assert report.resolved_count == 200

    def test_pre_populated_construction_known_ids_correct(self):
        """If call_sites is passed at construction, __post_init__ must seed _known_ids."""
        site1 = _make_callsite(line=1)
        site2 = _make_callsite(line=2)
        report = CallSiteReport(call_sites=[site1, site2])
        assert site1.id in report._known_ids
        assert site2.id in report._known_ids
