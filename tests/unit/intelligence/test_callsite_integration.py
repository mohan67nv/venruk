"""
Tests for Phase C2.8: CallSite AST Integration.

Validates:
  1.  ASTVisitor.call_sites populated for every ast.Call inside a callable.
  2.  CallSite fields: id, caller_callable_id, file_path, callee_expression,
      callee_name, start_line, start_col, end_line, end_col.
  3.  caller_callable_id uses canonical callable ID when unambiguous,
      falls back to legacy func ID for collision nodes.
  4.  Calls outside any callable (module-level) produce no CallSite records.
  5.  Legacy behavior unchanged: calls list and CALLS edges still created.
  6.  CallSiteCollector.collect():
        - RESOLVED when exactly one unambiguous candidate
        - AMBIGUOUS when multiple candidates OR single collision node
        - UNRESOLVED when no candidate found
        - DYNAMIC for getattr / setattr / eval / exec / globals / locals
  7.  PythonGraphBuilder.call_site_report populated after build().
  8.  Multiple files aggregated into one report.
  9.  Deterministic IDs (same source → same callsite IDs).
  10. Nested function calls tracked with correct caller.
  11. Method calls (callee_name = attribute name).
  12. No regression to existing CALLS edges.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from codecto.intelligence.ast_builder import ASTVisitor, PythonGraphBuilder
from codecto.intelligence.callsite import (
    CallResolutionState,
    CallSite,
    CallSiteReport,
)
from codecto.intelligence.callsite_collector import (
    DYNAMIC_CALLEE_NAMES,
    CallSiteCollector,
)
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
    """Write multiple source files and run PythonGraphBuilder.build()."""
    for name, source in files.items():
        (tmp_path / name).write_text(source)
    graph = _make_graph()
    builder = PythonGraphBuilder(graph, tmp_path)
    builder.build()
    return graph, builder


# ── 1. ASTVisitor.call_sites — basic population ────────────────────────────────

class TestASTVisitorCallSiteCapture:
    def test_empty_source_no_call_sites(self):
        _graph, visitor = _parse_source("")
        assert visitor.call_sites == []

    def test_function_with_no_calls_no_sites(self):
        source = "def foo():\n    x = 1\n"
        _graph, visitor = _parse_source(source)
        assert visitor.call_sites == []

    def test_single_call_produces_one_site(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        assert len(visitor.call_sites) == 1

    def test_multiple_calls_produce_multiple_sites(self):
        source = "def foo():\n    a()\n    b()\n    c()\n"
        _graph, visitor = _parse_source(source)
        assert len(visitor.call_sites) == 3

    def test_module_level_call_produces_no_site(self):
        """Calls outside a callable body are not captured (no current_function)."""
        source = "bar()\n"
        _graph, visitor = _parse_source(source)
        assert visitor.call_sites == []

    def test_call_inside_class_method_captured(self):
        source = "class A:\n    def method(self):\n        helper()\n"
        _graph, visitor = _parse_source(source)
        assert len(visitor.call_sites) == 1

    def test_nested_function_calls_both_captured(self):
        source = (
            "def outer():\n"
            "    inner_call()\n"
            "    def inner():\n"
            "        deep_call()\n"
        )
        _graph, visitor = _parse_source(source)
        callee_names = {cs.callee_name for cs in visitor.call_sites}
        assert "inner_call" in callee_names
        assert "deep_call" in callee_names


# ── 2. CallSite field correctness ─────────────────────────────────────────────

class TestCallSiteFields:
    def test_callee_name_direct_call(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert cs.callee_name == "bar"

    def test_callee_name_method_call(self):
        source = "def foo(self):\n    self.validate()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert cs.callee_name == "validate"

    def test_file_path_correct(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source, file_path="src/api.py")
        cs = visitor.call_sites[0]
        assert cs.file_path == "src/api.py"

    def test_id_matches_generate_id(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        expected = CallSite.generate_id(cs.file_path, cs.start_line, cs.start_col)
        assert cs.id == expected

    def test_start_line_correct(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        # bar() is on line 2
        assert cs.start_line == 2

    def test_start_col_correct(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        # bar() starts at column 4 (after 4-space indent)
        assert cs.start_col == 4

    def test_end_line_populated(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert cs.end_line >= cs.start_line

    def test_callee_expression_captured(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert "bar" in cs.callee_expression

    def test_callee_expression_includes_args(self):
        source = "def foo():\n    process(data, strict=True)\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert "process" in cs.callee_expression

    def test_method_callee_expression(self):
        source = "def foo(self):\n    self.validate(data)\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert "validate" in cs.callee_expression

    def test_callsite_is_frozen(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        with pytest.raises((AttributeError, TypeError)):
            cs.callee_name = "mutated"  # type: ignore[misc]


# ── 3. caller_callable_id — canonical vs legacy ───────────────────────────────

class TestCallerCallableId:
    def test_canonical_id_used_for_simple_function(self):
        source = "def foo():\n    bar()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        # Canonical ID starts with "callable:"
        assert cs.caller_callable_id.startswith("callable:")

    def test_canonical_id_used_for_class_method(self):
        source = "class A:\n    def method(self):\n        helper()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert cs.caller_callable_id.startswith("callable:")

    def test_canonical_id_encodes_qualified_name(self):
        source = "class UserService:\n    def validate(self):\n        check()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert "UserService.validate" in cs.caller_callable_id

    def test_nested_function_caller_is_nested_canonical(self):
        source = "def outer():\n    def inner():\n        leaf()\n    inner()\n"
        _graph, visitor = _parse_source(source)
        # Find the site for leaf() — its caller should be inner
        leaf_sites = [cs for cs in visitor.call_sites if cs.callee_name == "leaf"]
        assert len(leaf_sites) == 1
        assert "inner" in leaf_sites[0].caller_callable_id

    def test_collision_node_falls_back_to_legacy_id(self):
        """Phase C2.8.1 P0#1: every caller ID in a collision group is canonical.
        The old behavior (fallback to legacy for the second callable) is fixed."""
        source = (
            "class A:\n    def go(self):\n        run()\n"
            "class B:\n    def go(self):\n        run()\n"
        )
        _graph, visitor = _parse_source(source)
        go_sites = [cs for cs in visitor.call_sites if cs.callee_name == "run"]
        # P0#1 fix: both callables get their own canonical caller_callable_id
        assert len(go_sites) == 2
        caller_ids = [cs.caller_callable_id for cs in go_sites]
        assert all(cid.startswith("callable:") for cid in caller_ids), (
            f"All caller IDs must be canonical after P0#1 fix, got: {caller_ids}"
        )
        # The two callers must be distinct (A.go vs B.go)
        assert caller_ids[0] != caller_ids[1]


# ── 4. Legacy behavior unchanged ─────────────────────────────────────────────

class TestLegacyBehaviorUnchanged:
    def test_calls_list_still_populated(self):
        source = "def foo():\n    bar()\n"
        graph, visitor = _parse_source(source)
        func_node = graph.graph.nodes["func:mod.py:foo"]
        assert "bar" in func_node.get("calls", [])

    def test_calls_list_not_duplicated(self):
        source = "def foo():\n    bar()\n    bar()\n"
        graph, visitor = _parse_source(source)
        func_node = graph.graph.nodes["func:mod.py:foo"]
        calls = func_node.get("calls", [])
        assert calls.count("bar") == 1

    def test_calls_edges_still_created(self, tmp_path):
        """CALLS edges produced by _resolve_call_edges() are still present."""
        source = "def foo():\n    bar()\n\ndef bar():\n    pass\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        foo_id = "func:mod.py:foo"
        bar_id = "func:mod.py:bar"
        assert graph.graph.has_edge(foo_id, bar_id)
        edge_data = graph.graph.edges[foo_id, bar_id]
        assert edge_data.get("type") == EdgeType.CALLS

    def test_call_site_generation_does_not_remove_calls_list(self):
        source = "def foo():\n    x()\n    y()\n"
        graph, visitor = _parse_source(source)
        func_node = graph.graph.nodes["func:mod.py:foo"]
        assert "calls" in func_node
        assert set(func_node["calls"]) == {"x", "y"}


# ── 5. CallSiteCollector — resolution states ──────────────────────────────────

class TestCollectorResolved:
    def test_resolved_when_single_candidate(self, tmp_path):
        source = "def foo():\n    bar()\n\ndef bar():\n    pass\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        foo_bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        assert foo_bar_sites
        res = report.resolutions[foo_bar_sites[0].id]
        assert res.state is CallResolutionState.RESOLVED

    def test_resolved_callee_id_is_canonical(self, tmp_path):
        """Phase C2.8.1 P1#1: resolved_callee_id uses canonical alias, not legacy func ID."""
        source = "def foo():\n    bar()\n\ndef bar():\n    pass\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        res = report.resolutions[bar_sites[0].id]
        # Canonical form: callable:python:<path>:<qname>:<start>-<end>
        assert res.resolved_callee_id is not None
        assert res.resolved_callee_id.startswith("callable:")
        assert "mod.py" in res.resolved_callee_id
        assert "bar" in res.resolved_callee_id

    def test_resolved_confidence_one(self, tmp_path):
        source = "def foo():\n    bar()\n\ndef bar():\n    pass\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        bar_sites = [cs for cs in report.call_sites if cs.callee_name == "bar"]
        res = report.resolutions[bar_sites[0].id]
        assert res.confidence == 1.0


class TestCollectorUnresolved:
    def test_unresolved_when_no_candidate(self, tmp_path):
        source = "def foo():\n    completely_unknown_fn()\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == "completely_unknown_fn"]
        assert sites
        res = report.resolutions[sites[0].id]
        assert res.state is CallResolutionState.UNRESOLVED

    def test_unresolved_confidence_zero(self, tmp_path):
        source = "def foo():\n    ghost()\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == "ghost"]
        res = report.resolutions[sites[0].id]
        assert res.confidence == 0.0

    def test_unresolved_no_callee_id(self, tmp_path):
        source = "def foo():\n    ghost()\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == "ghost"]
        res = report.resolutions[sites[0].id]
        assert res.resolved_callee_id is None
        assert res.candidate_callee_ids == ()


class TestCollectorAmbiguous:
    def test_ambiguous_when_two_files_define_same_function(self, tmp_path):
        # Two files both define helper() + a caller in a third file
        source_a = "def helper():\n    pass\n"
        source_b = "def helper():\n    pass\n"
        source_c = "def foo():\n    helper()\n"
        graph, builder = _build(tmp_path, {
            "a.py": source_a, "b.py": source_b, "caller.py": source_c,
        })
        report = builder.call_site_report
        helper_sites = [cs for cs in report.call_sites if cs.callee_name == "helper"]
        assert helper_sites
        res = report.resolutions[helper_sites[0].id]
        assert res.state is CallResolutionState.AMBIGUOUS

    def test_ambiguous_has_two_candidates(self, tmp_path):
        source_a = "def helper():\n    pass\n"
        source_b = "def helper():\n    pass\n"
        source_c = "def foo():\n    helper()\n"
        graph, builder = _build(tmp_path, {
            "a.py": source_a, "b.py": source_b, "caller.py": source_c,
        })
        report = builder.call_site_report
        helper_sites = [cs for cs in report.call_sites if cs.callee_name == "helper"]
        res = report.resolutions[helper_sites[0].id]
        assert len(res.candidate_callee_ids) == 2

    def test_ambiguous_when_collision_node(self, tmp_path):
        """Single node with callable_collisions → AMBIGUOUS."""
        source = (
            "class A:\n    def run(self):\n        pass\n"
            "class B:\n    def run(self):\n        pass\n"
            "def caller():\n    run()\n"
        )
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        run_sites = [cs for cs in report.call_sites if cs.callee_name == "run"]
        assert run_sites
        res = report.resolutions[run_sites[0].id]
        assert res.state is CallResolutionState.AMBIGUOUS

    def test_ambiguous_confidence_half(self, tmp_path):
        source_a = "def helper():\n    pass\n"
        source_b = "def helper():\n    pass\n"
        source_c = "def foo():\n    helper()\n"
        graph, builder = _build(tmp_path, {
            "a.py": source_a, "b.py": source_b, "caller.py": source_c,
        })
        report = builder.call_site_report
        helper_sites = [cs for cs in report.call_sites if cs.callee_name == "helper"]
        res = report.resolutions[helper_sites[0].id]
        assert res.confidence == 0.5


class TestCollectorDynamic:
    @pytest.mark.parametrize("dynamic_name", sorted(DYNAMIC_CALLEE_NAMES))
    def test_dynamic_for_all_builtin_names(self, tmp_path, dynamic_name):
        source = f"def foo(obj):\n    {dynamic_name}(obj, 'x')\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == dynamic_name]
        assert sites, f"No CallSite for {dynamic_name}"
        res = report.resolutions[sites[0].id]
        assert res.state is CallResolutionState.DYNAMIC

    def test_dynamic_confidence_zero(self, tmp_path):
        source = "def foo(obj):\n    getattr(obj, 'method')\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == "getattr"]
        res = report.resolutions[sites[0].id]
        assert res.confidence == 0.0

    def test_dynamic_no_candidate_ids(self, tmp_path):
        source = "def foo():\n    eval('x')\n"
        graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        sites = [cs for cs in report.call_sites if cs.callee_name == "eval"]
        res = report.resolutions[sites[0].id]
        assert res.resolved_callee_id is None
        assert res.candidate_callee_ids == ()

    def test_dynamic_callee_names_set_contains_required(self):
        required = {"getattr", "setattr", "eval", "exec", "globals", "locals"}
        assert required.issubset(DYNAMIC_CALLEE_NAMES)


# ── 6. PythonGraphBuilder.call_site_report ────────────────────────────────────

class TestBuilderCallSiteReport:
    def test_call_site_report_type(self, tmp_path):
        _graph, builder = _build(tmp_path, {"mod.py": "def foo(): pass\n"})
        assert isinstance(builder.call_site_report, CallSiteReport)

    def test_empty_source_empty_report(self, tmp_path):
        _graph, builder = _build(tmp_path, {"mod.py": "def foo(): pass\n"})
        assert builder.call_site_report.total == 0

    def test_report_before_build_is_empty(self):
        graph = _make_graph()
        builder = PythonGraphBuilder(graph, Path("/tmp"))
        assert builder.call_site_report.total == 0

    def test_report_total_matches_call_count(self, tmp_path):
        source = "def foo():\n    a()\n    b()\n    c()\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        assert builder.call_site_report.total == 3

    def test_multiple_files_aggregated(self, tmp_path):
        source_a = "def foo():\n    x()\n"
        source_b = "def bar():\n    y()\n    z()\n"
        _graph, builder = _build(tmp_path, {"a.py": source_a, "b.py": source_b})
        assert builder.call_site_report.total == 3

    def test_all_sites_have_resolutions(self, tmp_path):
        source = "def foo():\n    a()\n\ndef a(): pass\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        for cs in report.call_sites:
            assert cs.id in report.resolutions

    def test_report_counts_correct(self, tmp_path):
        source = (
            "def foo():\n"
            "    bar()\n"           # RESOLVED
            "    mystery()\n"       # UNRESOLVED
            "    getattr(x, 'y')\n" # DYNAMIC
            "\ndef bar(): pass\n"
        )
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        assert report.resolved_count >= 1
        assert report.unresolved_count >= 1
        assert report.dynamic_count >= 1


# ── 7. Determinism ────────────────────────────────────────────────────────────

class TestDeterminism:
    def test_same_source_same_callsite_ids(self, tmp_path):
        source = "def foo():\n    bar()\n    baz()\n\ndef bar(): pass\ndef baz(): pass\n"

        for run in range(2):
            d = tmp_path / f"run{run}"
            d.mkdir()
            (d / "mod.py").write_text(source)
            g = _make_graph()
            b = PythonGraphBuilder(g, d)
            b.build()
            ids_run = tuple(sorted(cs.id for cs in b.call_site_report.call_sites))
            if run == 0:
                ids_first = ids_run
            else:
                assert ids_run == ids_first

    def test_same_source_same_resolution_states(self, tmp_path):
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"

        results = []
        for run in range(2):
            d = tmp_path / f"run{run}"
            d.mkdir()
            (d / "mod.py").write_text(source)
            g = _make_graph()
            b = PythonGraphBuilder(g, d)
            b.build()
            states = {cs.id: b.call_site_report.resolutions[cs.id].state
                      for cs in b.call_site_report.call_sites}
            results.append(states)

        assert results[0] == results[1]


# ── 8. Method calls ───────────────────────────────────────────────────────────

class TestMethodCalls:
    def test_method_call_creates_callsite(self):
        source = "class A:\n    def go(self):\n        self.helper()\n"
        _graph, visitor = _parse_source(source)
        sites = [cs for cs in visitor.call_sites if cs.callee_name == "helper"]
        assert len(sites) == 1

    def test_chained_attribute_call_captures_last_attribute(self):
        source = "def foo(self):\n    self.repo.save()\n"
        _graph, visitor = _parse_source(source)
        sites = [cs for cs in visitor.call_sites if cs.callee_name == "save"]
        assert len(sites) == 1

    def test_method_caller_id_is_canonical(self):
        source = "class A:\n    def go(self):\n        self.helper()\n"
        _graph, visitor = _parse_source(source)
        cs = visitor.call_sites[0]
        assert "A.go" in cs.caller_callable_id


# ── 9. Nested function calls ──────────────────────────────────────────────────

class TestNestedFunctionCalls:
    def test_nested_call_has_nested_caller(self):
        source = (
            "def outer():\n"
            "    def inner():\n"
            "        leaf()\n"
            "    inner()\n"
        )
        _graph, visitor = _parse_source(source)
        leaf_sites = [cs for cs in visitor.call_sites if cs.callee_name == "leaf"]
        assert len(leaf_sites) == 1
        # caller should encode "inner" in the qualified name
        assert "inner" in leaf_sites[0].caller_callable_id

    def test_outer_call_has_outer_caller(self):
        source = (
            "def outer():\n"
            "    def inner():\n"
            "        pass\n"
            "    inner()\n"
        )
        _graph, visitor = _parse_source(source)
        inner_sites = [cs for cs in visitor.call_sites if cs.callee_name == "inner"]
        assert len(inner_sites) == 1
        # caller is outer, not inner
        assert "outer" in inner_sites[0].caller_callable_id


# ── 10. CallSiteCollector direct API ─────────────────────────────────────────

class TestCallSiteCollectorDirect:
    def test_empty_call_sites_empty_report(self):
        graph = _make_graph()
        collector = CallSiteCollector(graph)
        report = collector.collect([])
        assert report.total == 0

    def test_all_call_sites_have_resolution(self):
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"
        graph, visitor = _parse_source(source)
        collector = CallSiteCollector(graph)
        report = collector.collect(visitor.call_sites)
        for cs in report.call_sites:
            assert cs.id in report.resolutions

    def test_candidates_sorted_for_determinism(self):
        """_find_candidates returns sorted node IDs."""
        graph = _make_graph()
        for name in ("func:b.py:x", "func:a.py:x"):
            graph.add_node(name, NodeType.FUNCTION, {
                "name": "x",
                "path": name.split(":")[1],
                "language": "python",
                "qualified_name": "x",
                "callable_kind": "module_function",
                "start_line": 1,
                "end_line": 2,
            })
        collector = CallSiteCollector(graph)
        candidates = collector._find_candidates("x")
        assert candidates == sorted(candidates)


# ── 11. Report serialization survives round-trip ──────────────────────────────

class TestReportRoundTrip:
    def test_call_site_report_json_round_trip(self, tmp_path):
        import json
        source = "def foo():\n    bar()\n\ndef bar(): pass\n"
        _graph, builder = _build(tmp_path, {"mod.py": source})
        report = builder.call_site_report
        serialized = json.dumps(report.as_dict())
        restored = CallSiteReport.from_dict(json.loads(serialized))
        assert restored.total == report.total
        assert set(restored.resolutions.keys()) == set(report.resolutions.keys())
