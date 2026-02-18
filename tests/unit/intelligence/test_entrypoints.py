"""
Phase C2 — EntrypointDetector unit and contract tests.
Phase C2.1 — Extended surface types: CLI, task, lambda, webhook, MQ consumer.

Required test cases (from spec):
  1.  Empty graph returns []
  2.  One API node returns one Entrypoint
  3.  Multiple API nodes return deterministic ordering
  4.  Duplicate API nodes do not create duplicate Entrypoints
  5.  Entrypoint IDs remain deterministic
  6.  Graph is not mutated
  7.  NodeType.FILE ignored
  8.  NodeType.FUNCTION ignored
  9.  NodeType.CLASS ignored
  10. Evidence payload correct
  11. Confidence HIGH for explicit decorator surfaces
  12. Source AST
  13. Kind API for HTTP routes
  14. Serialization compatibility

Phase C2.1 additions:
  15. CLI handler emits EntrypointKind.CLI
  16. Celery task emits EntrypointKind.JOB
  17. Lambda handler emits EntrypointKind.JOB with MEDIUM confidence
  18. Webhook handler emits EntrypointKind.WEBHOOK
  19. Message consumer emits EntrypointKind.MESSAGE_CONSUMER
  20. Scheduled job emits EntrypointKind.JOB
  21. Mixed surface types in one graph — each kind detected correctly
  22. Evidence payload includes callable_kind and surface_kind
"""

from __future__ import annotations

import json

import pytest

from venruk.intelligence.entrypoints import EntrypointDetector, _build_evidence
from venruk.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from venruk.intelligence.graph_ids import GraphIdResolver
from venruk.intelligence.graph_schema import CallableKind
from venruk.intelligence.reachability_models import (
    EntrypointKind,
    EntrypointSource,
    ReachabilityConfidence,
    _entrypoint_id,
)


# ── Graph builder helpers ─────────────────────────────────────────────────────

def _fresh_graph() -> KnowledgeGraph:
    return KnowledgeGraph()


def _add_api_node(
    graph: KnowledgeGraph,
    node_id: str,
    *,
    api_method: str = "GET",
    api_route: str = "/items",
    name: str = "handler",
    callable_kind: str = CallableKind.API_HANDLER,
) -> str:
    """Add a NodeType.API node to the graph and return its node_id."""
    graph.add_node(
        node_id,
        NodeType.API,
        {
            "name": name,
            "api_method": api_method,
            "api_route": api_route,
            "title": f"{api_method} {api_route}",
            "callable_kind": callable_kind,
        },
    )
    return node_id


def _add_file_node(graph: KnowledgeGraph, path: str = "src/a.py") -> str:
    node_id = GraphIdResolver.format_file_id(path)
    graph.add_node(node_id, NodeType.FILE, {"path": path})
    return node_id


def _add_function_node(
    graph: KnowledgeGraph, path: str = "src/a.py", name: str = "do_work"
) -> str:
    node_id = GraphIdResolver.format_func_id(path, name)
    graph.add_node(node_id, NodeType.FUNCTION, {"name": name, "path": path})
    return node_id


def _add_class_node(
    graph: KnowledgeGraph, path: str = "src/a.py", name: str = "MyClass"
) -> str:
    node_id = GraphIdResolver.format_class_id(path, name)
    graph.add_node(node_id, NodeType.CLASS, {"name": name, "path": path})
    return node_id


def _canonical_api_node_id(path: str, name: str) -> str:
    """GraphIdResolver.format_func_id is how PythonGraphBuilder creates API nodes."""
    return GraphIdResolver.format_func_id(path, name)


# ── Spec test 1: Empty graph returns [] ───────────────────────────────────────

class TestEmptyGraph:
    def test_empty_graph_returns_empty_list(self) -> None:
        detector = EntrypointDetector()
        result = detector.detect(_fresh_graph())
        assert result == []

    def test_graph_with_only_file_nodes_returns_empty_list(self) -> None:
        graph = _fresh_graph()
        _add_file_node(graph, "src/a.py")
        _add_file_node(graph, "src/b.py")
        detector = EntrypointDetector()
        assert detector.detect(graph) == []

    def test_graph_with_only_function_nodes_returns_empty_list(self) -> None:
        graph = _fresh_graph()
        _add_function_node(graph)
        detector = EntrypointDetector()
        assert detector.detect(graph) == []


# ── Spec test 2: One API node returns one Entrypoint ─────────────────────────

class TestSingleApiNode:
    def test_returns_list_of_one(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id, api_method="GET", api_route="/users")
        detector = EntrypointDetector()
        result = detector.detect(graph)
        assert len(result) == 1

    def test_node_id_preserved(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        assert result[0].node_id == node_id


# ── Spec test 3: Multiple API nodes return deterministic ordering ─────────────

class TestDeterministicOrdering:
    def test_sorted_by_node_id(self) -> None:
        graph = _fresh_graph()
        ids = [
            _canonical_api_node_id("src/z.py", "zebra"),
            _canonical_api_node_id("src/a.py", "alpha"),
            _canonical_api_node_id("src/m.py", "middle"),
        ]
        for nid in ids:
            _add_api_node(graph, nid)
        result = EntrypointDetector().detect(graph)
        returned_ids = [ep.node_id for ep in result]
        assert returned_ids == sorted(ids)

    def test_same_graph_always_same_order(self) -> None:
        graph = _fresh_graph()
        for i in range(10):
            nid = _canonical_api_node_id(f"src/m{i:02d}.py", f"handler_{i}")
            _add_api_node(graph, nid)
        detector = EntrypointDetector()
        r1 = [ep.node_id for ep in detector.detect(graph)]
        r2 = [ep.node_id for ep in detector.detect(graph)]
        assert r1 == r2

    def test_order_matches_lexicographic_node_id(self) -> None:
        graph = _fresh_graph()
        # Force a known order by choosing node IDs with predictable sort order
        nid_a = "func:src/api/a.py:fn_a"
        nid_b = "func:src/api/b.py:fn_b"
        nid_c = "func:src/api/c.py:fn_c"
        for nid in [nid_c, nid_a, nid_b]:  # insert in reverse order
            graph.add_node(nid, NodeType.API, {"name": "fn"})
        result = EntrypointDetector().detect(graph)
        assert [ep.node_id for ep in result] == [nid_a, nid_b, nid_c]


# ── Spec test 4: Duplicate API nodes do not create duplicate Entrypoints ──────

class TestDeduplication:
    def test_duplicate_node_id_suppressed(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        # networkx de-duplicates at the graph level (add_node is idempotent).
        _add_api_node(graph, node_id, api_method="GET", api_route="/users")
        # Re-add the same node via the underlying nx graph (updates properties only).
        graph.graph.add_node(node_id, type=NodeType.API, name="get_users")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1

    def test_multiple_distinct_nodes_not_suppressed(self) -> None:
        graph = _fresh_graph()
        ids = [
            _canonical_api_node_id("src/a.py", "fn_a"),
            _canonical_api_node_id("src/b.py", "fn_b"),
        ]
        for nid in ids:
            _add_api_node(graph, nid)
        result = EntrypointDetector().detect(graph)
        assert len(result) == 2


# ── Spec test 5: Entrypoint IDs remain deterministic ─────────────────────────

class TestDeterministicIds:
    def test_same_graph_same_ids_repeated_calls(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        detector = EntrypointDetector()
        ids1 = [ep.id for ep in detector.detect(graph)]
        ids2 = [ep.id for ep in detector.detect(graph)]
        assert ids1 == ids2

    def test_id_matches_reachability_models_helper(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        expected_id = _entrypoint_id(node_id, EntrypointKind.API)
        assert result[0].id == expected_id

    def test_different_node_ids_produce_different_entrypoint_ids(self) -> None:
        graph = _fresh_graph()
        nid_a = _canonical_api_node_id("src/a.py", "fn_a")
        nid_b = _canonical_api_node_id("src/b.py", "fn_b")
        for nid in [nid_a, nid_b]:
            _add_api_node(graph, nid)
        result = EntrypointDetector().detect(graph)
        assert result[0].id != result[1].id


# ── Spec test 6: Graph is not mutated ────────────────────────────────────────

class TestGraphImmutability:
    def test_node_count_unchanged_after_detect(self) -> None:
        graph = _fresh_graph()
        _add_api_node(graph, _canonical_api_node_id("src/a.py", "fn"))
        _add_file_node(graph)
        before = graph.graph.number_of_nodes()
        EntrypointDetector().detect(graph)
        assert graph.graph.number_of_nodes() == before

    def test_edge_count_unchanged_after_detect(self) -> None:
        graph = _fresh_graph()
        nid = _canonical_api_node_id("src/a.py", "fn")
        file_id = _add_file_node(graph)
        _add_api_node(graph, nid)
        graph.add_edge(file_id, nid, EdgeType.CONTAINS)
        before = graph.graph.number_of_edges()
        EntrypointDetector().detect(graph)
        assert graph.graph.number_of_edges() == before

    def test_node_properties_unchanged_after_detect(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/a.py", "fn")
        _add_api_node(graph, node_id, api_method="GET", api_route="/items")
        before = dict(graph.graph.nodes[node_id])
        EntrypointDetector().detect(graph)
        assert dict(graph.graph.nodes[node_id]) == before

    def test_empty_graph_unchanged(self) -> None:
        graph = _fresh_graph()
        EntrypointDetector().detect(graph)
        assert graph.graph.number_of_nodes() == 0
        assert graph.graph.number_of_edges() == 0


# ── Spec test 7: NodeType.FILE ignored ───────────────────────────────────────

class TestIgnoredNodeTypes:
    def test_file_nodes_ignored(self) -> None:
        graph = _fresh_graph()
        _add_file_node(graph, "src/a.py")
        assert EntrypointDetector().detect(graph) == []

    # Spec test 8: NodeType.FUNCTION ignored
    def test_function_nodes_ignored(self) -> None:
        graph = _fresh_graph()
        _add_function_node(graph)
        assert EntrypointDetector().detect(graph) == []

    # Spec test 9: NodeType.CLASS ignored
    def test_class_nodes_ignored(self) -> None:
        graph = _fresh_graph()
        _add_class_node(graph)
        assert EntrypointDetector().detect(graph) == []

    def test_all_non_api_types_ignored(self) -> None:
        graph = _fresh_graph()
        non_api_types = [
            (NodeType.FILE, "file:src/a.py"),
            (NodeType.FUNCTION, "func:src/a.py:fn"),
            (NodeType.CLASS, "class:src/a.py:Cls"),
            (NodeType.VULNERABILITY, "vuln:V-001"),
            (NodeType.SECRET, "secret:S-001"),
            (NodeType.DEPENDENCY, "dep:requests"),
            (NodeType.REPOSITORY, "repo:myrepo"),
            (NodeType.SERVICE, "service:db"),
            (NodeType.DATABASE, "db:postgres"),
            (NodeType.TEAM, "team:backend"),
        ]
        for ntype, nid in non_api_types:
            graph.graph.add_node(nid, type=ntype)
        result = EntrypointDetector().detect(graph)
        assert result == []

    def test_mixed_graph_only_returns_api_nodes(self) -> None:
        graph = _fresh_graph()
        api_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, api_id)
        _add_file_node(graph, "src/api/routes.py")
        _add_function_node(graph, "src/utils.py", "helper")
        _add_class_node(graph, "src/models.py", "User")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1
        assert result[0].node_id == api_id


# ── Spec test 10: Evidence payload correct ────────────────────────────────────

class TestEvidencePayload:
    def test_evidence_is_json_string(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id, api_method="GET", api_route="/users")
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert isinstance(payload, dict)

    def test_evidence_contains_node_type_api(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert payload["node_type"] == "API"

    def test_evidence_contains_graph_node_id(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert payload["graph_node_id"] == node_id

    def test_evidence_includes_api_method_when_known(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "create_item")
        _add_api_node(graph, node_id, api_method="POST", api_route="/items")
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert payload["api_method"] == "POST"

    def test_evidence_includes_api_route_when_known(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "create_item")
        _add_api_node(graph, node_id, api_method="POST", api_route="/items")
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert payload["api_route"] == "/items"

    def test_evidence_omits_api_method_when_unknown(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "fn")
        graph.graph.add_node(node_id, type=NodeType.API, api_method="UNKNOWN")
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert "api_method" not in payload

    def test_evidence_omits_api_route_when_unknown(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "fn")
        graph.graph.add_node(node_id, type=NodeType.API, api_route="UNKNOWN")
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert "api_route" not in payload

    def test_evidence_omits_api_method_when_absent(self) -> None:
        graph = _fresh_graph()
        node_id = "func:src/api/routes.py:fn"
        graph.graph.add_node(node_id, type=NodeType.API)
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert "api_method" not in payload


# ── Spec test 11: Confidence HIGH ────────────────────────────────────────────

class TestConfidence:
    def test_confidence_is_high(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        assert result[0].confidence == ReachabilityConfidence.HIGH

    def test_all_entrypoints_confidence_high(self) -> None:
        graph = _fresh_graph()
        for i in range(5):
            nid = _canonical_api_node_id(f"src/api/m{i}.py", f"fn_{i}")
            _add_api_node(graph, nid)
        result = EntrypointDetector().detect(graph)
        assert all(ep.confidence == ReachabilityConfidence.HIGH for ep in result)


# ── Spec test 12: Source AST ──────────────────────────────────────────────────

class TestSource:
    def test_source_is_ast(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        assert result[0].source == EntrypointSource.AST

    def test_all_entrypoints_source_ast(self) -> None:
        graph = _fresh_graph()
        for i in range(3):
            nid = _canonical_api_node_id(f"src/api/m{i}.py", f"fn_{i}")
            _add_api_node(graph, nid)
        result = EntrypointDetector().detect(graph)
        assert all(ep.source == EntrypointSource.AST for ep in result)


# ── Spec test 13: Kind API ────────────────────────────────────────────────────

class TestKind:
    def test_kind_is_api(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        assert result[0].kind == EntrypointKind.API

    def test_all_entrypoints_kind_api(self) -> None:
        graph = _fresh_graph()
        for i in range(4):
            nid = _canonical_api_node_id(f"src/api/m{i}.py", f"fn_{i}")
            _add_api_node(graph, nid)
        result = EntrypointDetector().detect(graph)
        assert all(ep.kind == EntrypointKind.API for ep in result)


# ── Spec test 14: Serialization compatibility ─────────────────────────────────

class TestSerializationCompatibility:
    def test_to_dict_round_trip_via_from_dict(self) -> None:
        from venruk.intelligence.reachability_models import Entrypoint as EntrypointModel
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id, api_method="GET", api_route="/users")
        result = EntrypointDetector().detect(graph)
        ep = result[0]
        restored = EntrypointModel.from_dict(ep.to_dict())
        assert restored.id == ep.id
        assert restored.node_id == ep.node_id
        assert restored.kind == ep.kind
        assert restored.source == ep.source
        assert restored.confidence == ep.confidence

    def test_to_dict_json_serializable(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "get_users")
        _add_api_node(graph, node_id)
        result = EntrypointDetector().detect(graph)
        import json as json_mod
        assert json_mod.dumps(result[0].to_dict())

    def test_evidence_parseable_from_serialized_entrypoint(self) -> None:
        graph = _fresh_graph()
        node_id = _canonical_api_node_id("src/api/routes.py", "create_user")
        _add_api_node(graph, node_id, api_method="POST", api_route="/users")
        result = EntrypointDetector().detect(graph)
        ep_dict = result[0].to_dict()
        evidence_payload = json.loads(ep_dict["evidence"])
        assert evidence_payload["node_type"] == "API"
        assert evidence_payload["api_method"] == "POST"


# ── _build_evidence helper ────────────────────────────────────────────────────

class TestBuildEvidence:
    def test_always_contains_node_type_and_graph_node_id(self) -> None:
        ev = _build_evidence("func:src/a.py:fn", {}, EntrypointKind.API)
        parsed = json.loads(ev)
        assert parsed["node_type"] == "API"
        assert parsed["graph_node_id"] == "func:src/a.py:fn"

    def test_includes_surface_kind(self) -> None:
        ev = _build_evidence("func:src/a.py:fn", {}, EntrypointKind.CLI)
        assert json.loads(ev)["surface_kind"] == "cli"

    def test_includes_known_api_method(self) -> None:
        ev = _build_evidence("func:src/a.py:fn", {"api_method": "DELETE"}, EntrypointKind.API)
        assert json.loads(ev)["api_method"] == "DELETE"

    def test_includes_known_api_route(self) -> None:
        ev = _build_evidence("func:src/a.py:fn", {"api_route": "/resources/{id}"}, EntrypointKind.API)
        assert json.loads(ev)["api_route"] == "/resources/{id}"

    def test_omits_unknown_api_method(self) -> None:
        ev = _build_evidence("func:src/a.py:fn", {"api_method": "UNKNOWN"}, EntrypointKind.API)
        assert "api_method" not in json.loads(ev)

    def test_omits_unknown_api_route(self) -> None:
        ev = _build_evidence("func:src/a.py:fn", {"api_route": "UNKNOWN"}, EntrypointKind.API)
        assert "api_route" not in json.loads(ev)

    def test_output_is_valid_json(self) -> None:
        ev = _build_evidence(
            "func:src/a.py:fn",
            {"api_method": "GET", "api_route": "/items"},
            EntrypointKind.API,
        )
        assert json.loads(ev)


# ── Detector statefulness ─────────────────────────────────────────────────────

class TestDetectorStateless:
    def test_single_instance_multiple_detections(self) -> None:
        detector = EntrypointDetector()
        g1 = _fresh_graph()
        n1 = _canonical_api_node_id("src/a.py", "fn_a")
        _add_api_node(g1, n1)

        g2 = _fresh_graph()
        n2 = _canonical_api_node_id("src/b.py", "fn_b")
        _add_api_node(g2, n2)

        r1 = detector.detect(g1)
        r2 = detector.detect(g2)

        assert len(r1) == 1
        assert r1[0].node_id == n1
        assert len(r2) == 1
        assert r2[0].node_id == n2

    def test_repeated_calls_on_same_graph_idempotent(self) -> None:
        graph = _fresh_graph()
        nid = _canonical_api_node_id("src/api.py", "get_items")
        _add_api_node(graph, nid)
        detector = EntrypointDetector()
        r1 = detector.detect(graph)
        r2 = detector.detect(graph)
        assert [ep.id for ep in r1] == [ep.id for ep in r2]


# ── Phase C2.1: Non-HTTP entrypoint surface types ─────────────────────────────

def _add_surface_node(
    graph: KnowledgeGraph,
    node_id: str,
    callable_kind: str,
    *,
    api_method: str = "CLI",
    name: str = "my_handler",
) -> str:
    """Add a NodeType.API node with a non-HTTP callable_kind."""
    graph.add_node(
        node_id,
        NodeType.API,
        {
            "name": name,
            "callable_kind": callable_kind,
            "api_method": api_method,
            "api_route": name,
            "title": f"{api_method} {name}",
        },
    )
    return node_id


class TestCliHandler:
    def test_cli_handler_detected(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/cli.py:scan"
        _add_surface_node(graph, nid, CallableKind.CLI_HANDLER, api_method="CLI", name="scan")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1
        assert result[0].kind == EntrypointKind.CLI

    def test_cli_handler_confidence_high(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/cli.py:scan"
        _add_surface_node(graph, nid, CallableKind.CLI_HANDLER)
        result = EntrypointDetector().detect(graph)
        assert result[0].confidence == ReachabilityConfidence.HIGH

    def test_cli_handler_source_ast(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/cli.py:scan"
        _add_surface_node(graph, nid, CallableKind.CLI_HANDLER)
        result = EntrypointDetector().detect(graph)
        assert result[0].source == EntrypointSource.AST

    def test_cli_handler_evidence_surface_kind(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/cli.py:scan"
        _add_surface_node(graph, nid, CallableKind.CLI_HANDLER)
        result = EntrypointDetector().detect(graph)
        payload = json.loads(result[0].evidence)
        assert payload["surface_kind"] == "cli"
        assert payload["callable_kind"] == CallableKind.CLI_HANDLER


class TestCeleryTask:
    def test_celery_task_detected(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/tasks.py:send_email"
        _add_surface_node(graph, nid, CallableKind.CELERY_TASK, api_method="TASK", name="send_email")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1
        assert result[0].kind == EntrypointKind.JOB

    def test_celery_task_confidence_high(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/tasks.py:send_email"
        _add_surface_node(graph, nid, CallableKind.CELERY_TASK)
        result = EntrypointDetector().detect(graph)
        assert result[0].confidence == ReachabilityConfidence.HIGH

    def test_celery_task_evidence_surface_kind(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/tasks.py:send_email"
        _add_surface_node(graph, nid, CallableKind.CELERY_TASK)
        result = EntrypointDetector().detect(graph)
        assert json.loads(result[0].evidence)["surface_kind"] == "job"


class TestLambdaHandler:
    def test_lambda_handler_detected(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/handler.py:handler"
        _add_surface_node(graph, nid, CallableKind.LAMBDA_HANDLER, api_method="LAMBDA", name="handler")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1
        assert result[0].kind == EntrypointKind.JOB

    def test_lambda_handler_confidence_medium(self) -> None:
        """Lambda is detected by naming convention — MEDIUM confidence."""
        graph = _fresh_graph()
        nid = "func:src/handler.py:handler"
        _add_surface_node(graph, nid, CallableKind.LAMBDA_HANDLER)
        result = EntrypointDetector().detect(graph)
        assert result[0].confidence == ReachabilityConfidence.MEDIUM

    def test_lambda_handler_evidence_surface_kind(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/handler.py:lambda_handler"
        _add_surface_node(graph, nid, CallableKind.LAMBDA_HANDLER)
        result = EntrypointDetector().detect(graph)
        assert json.loads(result[0].evidence)["surface_kind"] == "job"


class TestWebhookHandler:
    def test_webhook_handler_detected(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/webhooks.py:on_push"
        _add_surface_node(graph, nid, CallableKind.WEBHOOK_HANDLER, api_method="WEBHOOK")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1
        assert result[0].kind == EntrypointKind.WEBHOOK

    def test_webhook_handler_confidence_high(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/webhooks.py:on_push"
        _add_surface_node(graph, nid, CallableKind.WEBHOOK_HANDLER)
        result = EntrypointDetector().detect(graph)
        assert result[0].confidence == ReachabilityConfidence.HIGH


class TestMessageConsumer:
    def test_message_consumer_detected(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/consumers.py:process_order"
        _add_surface_node(graph, nid, CallableKind.MESSAGE_CONSUMER, api_method="SUBSCRIBE")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1
        assert result[0].kind == EntrypointKind.MESSAGE_CONSUMER

    def test_message_consumer_confidence_high(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/consumers.py:process_order"
        _add_surface_node(graph, nid, CallableKind.MESSAGE_CONSUMER)
        result = EntrypointDetector().detect(graph)
        assert result[0].confidence == ReachabilityConfidence.HIGH


class TestScheduledJob:
    def test_scheduled_job_detected(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/jobs.py:cleanup_old_records"
        _add_surface_node(graph, nid, CallableKind.SCHEDULED_JOB, api_method="SCHEDULED")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 1
        assert result[0].kind == EntrypointKind.JOB

    def test_scheduled_job_confidence_high(self) -> None:
        graph = _fresh_graph()
        nid = "func:src/jobs.py:cleanup_old_records"
        _add_surface_node(graph, nid, CallableKind.SCHEDULED_JOB)
        result = EntrypointDetector().detect(graph)
        assert result[0].confidence == ReachabilityConfidence.HIGH


class TestMixedSurfaceTypes:
    """All surface types in a single graph are detected and classified correctly."""

    def test_all_surface_types_detected(self) -> None:
        graph = _fresh_graph()
        surfaces = {
            "func:src/api.py:get_items":       (CallableKind.API_HANDLER,     EntrypointKind.API),
            "func:src/cli.py:scan":            (CallableKind.CLI_HANDLER,     EntrypointKind.CLI),
            "func:src/tasks.py:send_email":    (CallableKind.CELERY_TASK,     EntrypointKind.JOB),
            "func:src/handler.py:handler":     (CallableKind.LAMBDA_HANDLER,  EntrypointKind.JOB),
            "func:src/webhooks.py:on_push":    (CallableKind.WEBHOOK_HANDLER, EntrypointKind.WEBHOOK),
            "func:src/consumers.py:process":   (CallableKind.MESSAGE_CONSUMER, EntrypointKind.MESSAGE_CONSUMER),
            "func:src/jobs.py:cleanup":        (CallableKind.SCHEDULED_JOB,  EntrypointKind.JOB),
        }
        for nid, (ck, _) in surfaces.items():
            _add_surface_node(graph, nid, ck)

        result = EntrypointDetector().detect(graph)
        assert len(result) == len(surfaces)

        by_node = {ep.node_id: ep for ep in result}
        for nid, (_, expected_kind) in surfaces.items():
            assert by_node[nid].kind == expected_kind, (
                f"node {nid}: expected {expected_kind}, got {by_node[nid].kind}"
            )

    def test_mixed_graph_with_function_nodes_ignored(self) -> None:
        graph = _fresh_graph()
        _add_surface_node(graph, "func:src/api.py:get_items", CallableKind.API_HANDLER)
        _add_surface_node(graph, "func:src/cli.py:scan", CallableKind.CLI_HANDLER)
        _add_function_node(graph, "src/utils.py", "helper")
        _add_file_node(graph, "src/utils.py")
        result = EntrypointDetector().detect(graph)
        assert len(result) == 2
        assert all(r.kind in (EntrypointKind.API, EntrypointKind.CLI) for r in result)

    def test_ordering_stable_across_surface_types(self) -> None:
        """Sorting by (node_id, kind.value) must be stable regardless of insertion order."""
        graph = _fresh_graph()
        nids = [
            ("func:src/z_api.py:get_z", CallableKind.API_HANDLER),
            ("func:src/a_cli.py:cmd_a", CallableKind.CLI_HANDLER),
            ("func:src/m_task.py:job_m", CallableKind.CELERY_TASK),
        ]
        for nid, ck in nids:
            _add_surface_node(graph, nid, ck)
        result = EntrypointDetector().detect(graph)
        returned_ids = [ep.node_id for ep in result]
        assert returned_ids == sorted(nid for nid, _ in nids)
