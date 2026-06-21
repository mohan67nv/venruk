"""
Phase C2.5 — CallResolver unit and contract tests.

Required test cases (from spec):
  1.  Empty graph
  2.  Fully resolved graph
  3.  Missing symbol
  4.  Ambiguous match
  5.  Dynamic call
  6.  Deterministic ordering
  7.  No graph mutation
  8.  Serialization compatibility
  9.  Confidence impact values
  10. Multiple diagnostics

Additional tests cover:
  - All DYNAMIC_CALL_NAMES produce DYNAMIC_CALL diagnostics
  - FILE / CLASS / VULNERABILITY nodes are not inspected as callers
  - Resolved + unresolved calls mixed on the same caller node
  - Resolver is stateless (same instance, different graphs)
  - repeated calls on same graph are idempotent
  - file_path taken from caller node's "path" property
  - suggested_next_step is populated
  - Empty "calls" list produces no diagnostics
  - caller node with no "calls" property produces no diagnostics
"""

from __future__ import annotations

import json

import pytest

from codecto.intelligence.call_resolver import (
    DYNAMIC_CALL_NAMES,
    CallResolver,
    _classify,
    _IMPACT_AMBIGUOUS,
    _IMPACT_DYNAMIC,
    _IMPACT_MISSING,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.reachability_models import UnresolvedCallReason


# ── Graph builder helpers ─────────────────────────────────────────────────────

def _graph() -> KnowledgeGraph:
    return KnowledgeGraph()


def _add_func(
    graph: KnowledgeGraph,
    path: str,
    name: str,
    calls: list[str] | None = None,
) -> str:
    node_id = GraphIdResolver.format_func_id(path, name)
    props: dict = {"name": name, "path": path}
    if calls is not None:
        props["calls"] = calls
    graph.add_node(node_id, NodeType.FUNCTION, props)
    return node_id


def _add_api(
    graph: KnowledgeGraph,
    path: str,
    name: str,
    calls: list[str] | None = None,
    api_method: str = "GET",
    api_route: str = "/items",
) -> str:
    node_id = GraphIdResolver.format_func_id(path, name)
    props: dict = {
        "name": name,
        "path": path,
        "api_method": api_method,
        "api_route": api_route,
    }
    if calls is not None:
        props["calls"] = calls
    graph.add_node(node_id, NodeType.API, props)
    return node_id


def _add_calls_edge(graph: KnowledgeGraph, src_id: str, tgt_id: str) -> None:
    graph.add_edge(src_id, tgt_id, EdgeType.CALLS)


# ── Spec test 1: Empty graph ──────────────────────────────────────────────────

class TestEmptyGraph:
    def test_empty_graph_returns_empty_list(self) -> None:
        assert CallResolver().resolve(_graph()) == []

    def test_graph_with_no_function_nodes_returns_empty_list(self) -> None:
        g = _graph()
        g.graph.add_node("file:src/a.py", type=NodeType.FILE, path="src/a.py")
        assert CallResolver().resolve(g) == []

    def test_graph_with_function_node_no_calls_property(self) -> None:
        g = _graph()
        nid = _add_func(g, "src/a.py", "do_work")  # no calls kwarg → no property
        assert CallResolver().resolve(g) == []

    def test_graph_with_function_node_empty_calls_list(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "do_work", calls=[])
        assert CallResolver().resolve(g) == []


# ── Spec test 2: Fully resolved graph ────────────────────────────────────────

class TestFullyResolvedGraph:
    def test_all_calls_resolved_no_diagnostics(self) -> None:
        g = _graph()
        callee_id = _add_func(g, "src/utils.py", "helper")
        caller_id = _add_func(g, "src/api.py", "get_items", calls=["helper"])
        _add_calls_edge(g, caller_id, callee_id)
        assert CallResolver().resolve(g) == []

    def test_api_calling_function_fully_resolved(self) -> None:
        g = _graph()
        callee_id = _add_func(g, "src/db.py", "run_query")
        caller_id = _add_api(g, "src/api.py", "get_users", calls=["run_query"])
        _add_calls_edge(g, caller_id, callee_id)
        assert CallResolver().resolve(g) == []

    def test_multiple_resolved_calls_no_diagnostics(self) -> None:
        g = _graph()
        fn_a = _add_func(g, "src/a.py", "fn_a")
        fn_b = _add_func(g, "src/b.py", "fn_b")
        caller = _add_func(g, "src/c.py", "caller", calls=["fn_a", "fn_b"])
        _add_calls_edge(g, caller, fn_a)
        _add_calls_edge(g, caller, fn_b)
        assert CallResolver().resolve(g) == []

    def test_partially_resolved_mixed(self) -> None:
        """One resolved, one unresolved → only unresolved emitted."""
        g = _graph()
        fn_a = _add_func(g, "src/a.py", "fn_a")
        caller = _add_func(g, "src/c.py", "caller", calls=["fn_a", "nonexistent"])
        _add_calls_edge(g, caller, fn_a)
        result = CallResolver().resolve(g)
        assert len(result) == 1
        assert result[0].callee_name == "nonexistent"


# ── Spec test 3: Missing symbol ───────────────────────────────────────────────

class TestMissingSymbol:
    def test_callee_not_in_graph_produces_missing_symbol(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "handler", calls=["nonexistent_fn"])
        result = CallResolver().resolve(g)
        assert len(result) == 1
        assert result[0].reason == UnresolvedCallReason.MISSING_SYMBOL

    def test_missing_symbol_callee_name_preserved(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "handler", calls=["mystery_func"])
        result = CallResolver().resolve(g)
        assert result[0].callee_name == "mystery_func"

    def test_missing_symbol_caller_id_preserved(self) -> None:
        g = _graph()
        caller_id = _add_func(g, "src/a.py", "handler", calls=["mystery_func"])
        result = CallResolver().resolve(g)
        assert result[0].caller_node_id == caller_id

    def test_missing_symbol_file_path_from_node_property(self) -> None:
        g = _graph()
        _add_func(g, "src/api/routes.py", "handler", calls=["mystery_func"])
        result = CallResolver().resolve(g)
        assert result[0].file_path == "src/api/routes.py"

    def test_missing_symbol_on_api_node(self) -> None:
        g = _graph()
        _add_api(g, "src/api.py", "get_items", calls=["undefined_service"])
        result = CallResolver().resolve(g)
        assert result[0].reason == UnresolvedCallReason.MISSING_SYMBOL


# ── Spec test 4: Ambiguous match ──────────────────────────────────────────────

class TestAmbiguousMatch:
    def test_two_nodes_same_name_produces_ambiguous(self) -> None:
        g = _graph()
        # Two different files export the same function name
        _add_func(g, "src/a.py", "process")
        _add_func(g, "src/b.py", "process")
        caller = _add_func(g, "src/c.py", "caller", calls=["process"])
        result = CallResolver().resolve(g)
        assert len(result) == 1
        assert result[0].reason == UnresolvedCallReason.AMBIGUOUS_MATCH

    def test_three_nodes_same_name_produces_ambiguous(self) -> None:
        g = _graph()
        for i in range(3):
            _add_func(g, f"src/module_{i}.py", "process")
        caller = _add_func(g, "src/caller.py", "main", calls=["process"])
        result = CallResolver().resolve(g)
        assert result[0].reason == UnresolvedCallReason.AMBIGUOUS_MATCH

    def test_ambiguous_callee_name_preserved(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "compute")
        _add_func(g, "src/b.py", "compute")
        _add_func(g, "src/c.py", "caller", calls=["compute"])
        result = CallResolver().resolve(g)
        assert result[0].callee_name == "compute"

    def test_single_candidate_not_ambiguous(self) -> None:
        """Only one node with that name → MISSING_SYMBOL (no edge), not AMBIGUOUS."""
        g = _graph()
        _add_func(g, "src/a.py", "only_once")
        caller = _add_func(g, "src/b.py", "caller", calls=["only_once"])
        # No CALLS edge added → should be MISSING_SYMBOL
        result = CallResolver().resolve(g)
        assert result[0].reason == UnresolvedCallReason.MISSING_SYMBOL


# ── Spec test 5: Dynamic call ─────────────────────────────────────────────────

class TestDynamicCall:
    @pytest.mark.parametrize("name", sorted(DYNAMIC_CALL_NAMES))
    def test_all_dynamic_sentinels_produce_dynamic_call(self, name: str) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "handler", calls=[name])
        result = CallResolver().resolve(g)
        assert len(result) == 1
        assert result[0].reason == UnresolvedCallReason.DYNAMIC_CALL

    def test_eval_is_dynamic_even_if_node_named_eval_exists(self) -> None:
        """Dynamic sentinel overrides all other checks."""
        g = _graph()
        # A function named "eval" exists in the graph
        _add_func(g, "src/shadow.py", "eval")
        caller = _add_func(g, "src/a.py", "handler", calls=["eval"])
        result = CallResolver().resolve(g)
        assert result[0].reason == UnresolvedCallReason.DYNAMIC_CALL

    def test_getattr_dynamic_call(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "handler", calls=["getattr"])
        result = CallResolver().resolve(g)
        assert result[0].reason == UnresolvedCallReason.DYNAMIC_CALL

    def test_dynamic_call_has_correct_confidence_impact(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "handler", calls=["eval"])
        result = CallResolver().resolve(g)
        assert result[0].confidence_impact == _IMPACT_DYNAMIC


# ── Spec test 6: Deterministic ordering ──────────────────────────────────────

class TestDeterministicOrdering:
    def test_sorted_by_caller_node_id_then_callee_name(self) -> None:
        g = _graph()
        # Two callers with unresolved calls; insert in reverse expected order
        id_z = _add_func(g, "src/z.py", "fn_z", calls=["missing_z"])
        id_a = _add_func(g, "src/a.py", "fn_a", calls=["missing_a"])
        result = CallResolver().resolve(g)
        assert result[0].caller_node_id < result[1].caller_node_id

    def test_same_caller_multiple_callees_sorted_by_name(self) -> None:
        g = _graph()
        caller = _add_func(g, "src/a.py", "fn", calls=["zebra", "apple", "mango"])
        result = CallResolver().resolve(g)
        names = [r.callee_name for r in result]
        assert names == sorted(names)

    def test_same_caller_same_callee_sorted_by_reason(self) -> None:
        """Corner case: same caller_node_id and callee_name — sort by reason.value."""
        # In practice this shouldn't arise (same caller can't have two reasons for
        # the same callee), but the sort key includes reason for completeness.
        from codecto.intelligence.reachability_models import UnresolvedCall
        ucs = [
            UnresolvedCall("a", "fn", "src/a.py", UnresolvedCallReason.MISSING_SYMBOL),
            UnresolvedCall("a", "fn", "src/a.py", UnresolvedCallReason.AMBIGUOUS_MATCH),
        ]
        ucs.sort(key=lambda uc: (uc.caller_node_id, uc.callee_name, uc.reason.value))
        assert ucs[0].reason == UnresolvedCallReason.AMBIGUOUS_MATCH  # 'a' < 'm'

    def test_repeated_calls_produce_same_order(self) -> None:
        g = _graph()
        for i in range(5):
            _add_func(g, f"src/m{i:02d}.py", f"fn_{i}", calls=[f"missing_{i}"])
        resolver = CallResolver()
        r1 = [(d.caller_node_id, d.callee_name) for d in resolver.resolve(g)]
        r2 = [(d.caller_node_id, d.callee_name) for d in resolver.resolve(g)]
        assert r1 == r2


# ── Spec test 7: No graph mutation ───────────────────────────────────────────

class TestNoGraphMutation:
    def test_node_count_unchanged(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["missing"])
        before = g.graph.number_of_nodes()
        CallResolver().resolve(g)
        assert g.graph.number_of_nodes() == before

    def test_edge_count_unchanged(self) -> None:
        g = _graph()
        fn_a = _add_func(g, "src/a.py", "fn_a")
        caller = _add_func(g, "src/b.py", "caller", calls=["fn_a", "missing"])
        _add_calls_edge(g, caller, fn_a)
        before = g.graph.number_of_edges()
        CallResolver().resolve(g)
        assert g.graph.number_of_edges() == before

    def test_node_properties_unchanged(self) -> None:
        g = _graph()
        nid = _add_func(g, "src/a.py", "fn", calls=["missing"])
        before = dict(g.graph.nodes[nid])
        CallResolver().resolve(g)
        assert dict(g.graph.nodes[nid]) == before

    def test_empty_graph_stays_empty(self) -> None:
        g = _graph()
        CallResolver().resolve(g)
        assert g.graph.number_of_nodes() == 0
        assert g.graph.number_of_edges() == 0


# ── Spec test 8: Serialization compatibility ──────────────────────────────────

class TestSerializationCompatibility:
    def test_to_dict_json_serializable(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["missing_fn"])
        result = CallResolver().resolve(g)
        assert json.dumps(result[0].to_dict())

    def test_from_dict_round_trip(self) -> None:
        from codecto.intelligence.reachability_models import UnresolvedCall
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["missing_fn"])
        original = CallResolver().resolve(g)[0]
        restored = UnresolvedCall.from_dict(original.to_dict())
        assert restored.caller_node_id == original.caller_node_id
        assert restored.callee_name == original.callee_name
        assert restored.file_path == original.file_path
        assert restored.reason == original.reason
        assert restored.confidence_impact == original.confidence_impact

    def test_dynamic_call_serializable(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["eval"])
        result = CallResolver().resolve(g)
        assert json.dumps(result[0].to_dict())

    def test_ambiguous_match_serializable(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "shared")
        _add_func(g, "src/b.py", "shared")
        _add_func(g, "src/c.py", "caller", calls=["shared"])
        result = CallResolver().resolve(g)
        assert json.dumps(result[0].to_dict())


# ── Spec test 9: Confidence impact values ────────────────────────────────────

class TestConfidenceImpactValues:
    def test_missing_symbol_impact(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["no_such_fn"])
        result = CallResolver().resolve(g)
        assert result[0].confidence_impact == _IMPACT_MISSING
        assert result[0].confidence_impact == 0.5

    def test_dynamic_call_impact(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["getattr"])
        result = CallResolver().resolve(g)
        assert result[0].confidence_impact == _IMPACT_DYNAMIC
        assert result[0].confidence_impact == 0.5

    def test_ambiguous_match_impact(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "shared")
        _add_func(g, "src/b.py", "shared")
        _add_func(g, "src/c.py", "caller", calls=["shared"])
        result = CallResolver().resolve(g)
        assert result[0].confidence_impact == _IMPACT_AMBIGUOUS
        assert result[0].confidence_impact == 0.3

    def test_all_impacts_within_valid_range(self) -> None:
        for impact in (_IMPACT_DYNAMIC, _IMPACT_AMBIGUOUS, _IMPACT_MISSING):
            assert 0.0 <= impact <= 1.0

    def test_ambiguous_lower_than_missing(self) -> None:
        """Ambiguous has a lower impact than missing because a candidate exists."""
        assert _IMPACT_AMBIGUOUS < _IMPACT_MISSING

    def test_suggested_next_step_populated(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["no_such_fn"])
        result = CallResolver().resolve(g)
        assert result[0].suggested_next_step is not None
        assert len(result[0].suggested_next_step) > 0


# ── Spec test 10: Multiple diagnostics ───────────────────────────────────────

class TestMultipleDiagnostics:
    def test_multiple_callers_with_unresolved_calls(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn_a", calls=["missing_x"])
        _add_func(g, "src/b.py", "fn_b", calls=["missing_y"])
        _add_func(g, "src/c.py", "fn_c", calls=["missing_z"])
        result = CallResolver().resolve(g)
        assert len(result) == 3

    def test_single_caller_multiple_unresolved(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "big_fn", calls=["alpha", "beta", "gamma"])
        result = CallResolver().resolve(g)
        assert len(result) == 3

    def test_mixed_reasons_multiple_diagnostics(self) -> None:
        g = _graph()
        # MISSING: "no_such"
        # DYNAMIC: "eval"
        # AMBIGUOUS: "shared" (two nodes)
        _add_func(g, "src/x.py", "shared")
        _add_func(g, "src/y.py", "shared")
        caller = _add_func(g, "src/a.py", "fn", calls=["no_such", "eval", "shared"])
        result = CallResolver().resolve(g)
        assert len(result) == 3
        reasons = {d.reason for d in result}
        assert UnresolvedCallReason.MISSING_SYMBOL in reasons
        assert UnresolvedCallReason.DYNAMIC_CALL in reasons
        assert UnresolvedCallReason.AMBIGUOUS_MATCH in reasons

    def test_api_and_function_callers_combined(self) -> None:
        g = _graph()
        _add_api(g, "src/api.py", "route_fn", calls=["missing_service"])
        _add_func(g, "src/service.py", "service_fn", calls=["missing_repo"])
        result = CallResolver().resolve(g)
        assert len(result) == 2


# ── Non-caller node types are ignored ────────────────────────────────────────

class TestNonCallerNodesIgnored:
    def test_file_node_with_calls_property_ignored(self) -> None:
        """FILE nodes should never be callers, but if they have a calls property it's ignored."""
        g = _graph()
        g.graph.add_node("file:src/a.py", type=NodeType.FILE, path="src/a.py", calls=["fn"])
        assert CallResolver().resolve(g) == []

    def test_class_node_ignored(self) -> None:
        g = _graph()
        g.graph.add_node("class:src/a.py:Foo", type=NodeType.CLASS, name="Foo", calls=["fn"])
        assert CallResolver().resolve(g) == []

    def test_vulnerability_node_ignored(self) -> None:
        g = _graph()
        g.graph.add_node("vuln:V-001", type=NodeType.VULNERABILITY, calls=["something"])
        assert CallResolver().resolve(g) == []


# ── Resolver statefulness ─────────────────────────────────────────────────────

class TestResolverStateless:
    def test_same_instance_different_graphs(self) -> None:
        resolver = CallResolver()
        g1 = _graph()
        _add_func(g1, "src/a.py", "fn_a", calls=["missing_a"])
        g2 = _graph()
        _add_func(g2, "src/b.py", "fn_b", calls=["missing_b"])

        r1 = resolver.resolve(g1)
        r2 = resolver.resolve(g2)

        assert len(r1) == 1 and r1[0].callee_name == "missing_a"
        assert len(r2) == 1 and r2[0].callee_name == "missing_b"

    def test_idempotent_on_same_graph(self) -> None:
        g = _graph()
        _add_func(g, "src/a.py", "fn", calls=["missing"])
        resolver = CallResolver()
        r1 = [(d.caller_node_id, d.callee_name, d.reason) for d in resolver.resolve(g)]
        r2 = [(d.caller_node_id, d.callee_name, d.reason) for d in resolver.resolve(g)]
        assert r1 == r2


# ── _classify helper ──────────────────────────────────────────────────────────

class TestClassifyHelper:
    def test_dynamic_sentinel_classified_as_dynamic(self) -> None:
        reason, impact, hint = _classify("eval", {})
        assert reason == UnresolvedCallReason.DYNAMIC_CALL
        assert impact == _IMPACT_DYNAMIC
        assert hint

    def test_multiple_candidates_classified_as_ambiguous(self) -> None:
        reason, impact, hint = _classify("fn", {"fn": ["id1", "id2"]})
        assert reason == UnresolvedCallReason.AMBIGUOUS_MATCH
        assert impact == _IMPACT_AMBIGUOUS

    def test_zero_candidates_classified_as_missing(self) -> None:
        reason, impact, hint = _classify("unknown_fn", {})
        assert reason == UnresolvedCallReason.MISSING_SYMBOL
        assert impact == _IMPACT_MISSING

    def test_single_candidate_classified_as_missing(self) -> None:
        """One candidate but no edge created → treated as MISSING (edge was expected)."""
        reason, impact, hint = _classify("fn", {"fn": ["only_one"]})
        assert reason == UnresolvedCallReason.MISSING_SYMBOL

    def test_dynamic_takes_priority_over_ambiguous(self) -> None:
        """Even if multiple nodes named "getattr" exist, DYNAMIC_CALL wins."""
        reason, _, _ = _classify("getattr", {"getattr": ["id1", "id2"]})
        assert reason == UnresolvedCallReason.DYNAMIC_CALL
