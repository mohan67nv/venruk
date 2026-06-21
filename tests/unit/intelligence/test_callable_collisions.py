"""
Tests for Phase C2.7: Callable Collision Hardening.

Validates:
  1. CallableCollision and CollisionReport data models.
  2. ASTVisitor / PythonGraphBuilder collision detection during graph construction.
  3. Alias merge — both canonical aliases survive a collision.
  4. callable_collisions metadata on colliding nodes.
  5. GraphValidator WARNING for callable_node_collision.
  6. GraphValidator ERROR for duplicate_canonical_callable_alias.
  7. GraphIdResolver.resolve_all(), find_callables_by_name(),
     find_ambiguous_callables(), find_colliding_callable_nodes().
  8. CallableMigrationReadiness report.
  9. Backward compatibility — existing node IDs and non-colliding callables unchanged.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from codecto.intelligence.ast_builder import ASTVisitor, PythonGraphBuilder
from codecto.intelligence.callable_collision import (
    CallableCollision,
    CollisionReport,
    _build_migration_readiness,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.graph_schema import (
    CALLABLE_COLLISION_KEY,
    CALLABLE_ID_PREFIX,
)
from codecto.intelligence.graph_validation import GraphValidationReport, GraphValidator


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_graph() -> KnowledgeGraph:
    return KnowledgeGraph()


def _parse_source(source: str, file_path: str = "mod.py") -> KnowledgeGraph:
    """Parse a Python source string into a fresh KnowledgeGraph."""
    graph = _make_graph()
    file_node_id = f"file:{file_path}"
    graph.add_node(file_node_id, NodeType.FILE, {"path": file_path})
    tree = ast.parse(source)
    visitor = ASTVisitor(graph, file_node_id, file_path)
    visitor.visit(tree)
    return graph, visitor


def _build_graph_from_file(tmp_path: Path, source: str, file_name: str = "mod.py") -> tuple[KnowledgeGraph, PythonGraphBuilder]:
    """Write source to a temp file and run PythonGraphBuilder.build()."""
    src_file = tmp_path / file_name
    src_file.write_text(source)
    graph = _make_graph()
    builder = PythonGraphBuilder(graph, tmp_path)
    builder.build()
    return graph, builder


# ── 1. CallableCollision data model ──────────────────────────────────────────

class TestCallableCollisionModel:
    def test_frozen_immutable(self):
        c = CallableCollision(
            func_id="func:a.py:foo",
            file_path="a.py",
            func_name="foo",
            existing_qualified_name="A.foo",
            incoming_qualified_name="B.foo",
            existing_start_line=2,
            incoming_start_line=7,
            existing_end_line=4,
            incoming_end_line=9,
            existing_canonical_id="callable:python:a.py:A.foo:2-4",
            incoming_canonical_id="callable:python:a.py:B.foo:7-9",
        )
        with pytest.raises((AttributeError, TypeError)):
            c.func_id = "mutated"  # type: ignore[misc]

    def test_as_dict_complete(self):
        c = CallableCollision(
            func_id="func:a.py:foo",
            file_path="a.py",
            func_name="foo",
            existing_qualified_name="A.foo",
            incoming_qualified_name="B.foo",
            existing_start_line=2,
            incoming_start_line=7,
            existing_end_line=4,
            incoming_end_line=9,
            existing_canonical_id="callable:python:a.py:A.foo:2-4",
            incoming_canonical_id="callable:python:a.py:B.foo:7-9",
        )
        d = c.as_dict()
        assert d["func_id"] == "func:a.py:foo"
        assert d["existing_qualified_name"] == "A.foo"
        assert d["incoming_qualified_name"] == "B.foo"
        assert d["existing_canonical_id"] == "callable:python:a.py:A.foo:2-4"
        assert d["incoming_canonical_id"] == "callable:python:a.py:B.foo:7-9"


# ── 2. CollisionReport data model ─────────────────────────────────────────────

class TestCollisionReport:
    def _make_collision(self, func_id="func:a.py:foo", file_path="a.py"):
        return CallableCollision(
            func_id=func_id,
            file_path=file_path,
            func_name="foo",
            existing_qualified_name="A.foo",
            incoming_qualified_name="B.foo",
            existing_start_line=1,
            incoming_start_line=5,
            existing_end_line=3,
            incoming_end_line=7,
            existing_canonical_id=None,
            incoming_canonical_id="callable:python:a.py:B.foo:5-7",
        )

    def test_empty_report(self):
        r = CollisionReport()
        assert r.total == 0
        assert not r.has_collisions
        assert r.affected_files == []
        assert r.by_file() == {}
        assert r.by_func_id() == {}
        assert "No callable" in r.summary()

    def test_total_and_has_collisions(self):
        r = CollisionReport()
        r.collisions.append(self._make_collision())
        assert r.total == 1
        assert r.has_collisions

    def test_affected_files_deduped(self):
        r = CollisionReport()
        r.collisions.append(self._make_collision(file_path="a.py"))
        r.collisions.append(self._make_collision(file_path="a.py"))
        r.collisions.append(self._make_collision(file_path="b.py"))
        files = r.affected_files
        assert files.count("a.py") == 1
        assert "b.py" in files
        assert len(files) == 2

    def test_by_file_grouping(self):
        r = CollisionReport()
        r.collisions.append(self._make_collision(func_id="func:a.py:foo", file_path="a.py"))
        r.collisions.append(self._make_collision(func_id="func:b.py:foo", file_path="b.py"))
        grouped = r.by_file()
        assert "a.py" in grouped
        assert "b.py" in grouped
        assert len(grouped["a.py"]) == 1

    def test_by_func_id_grouping(self):
        r = CollisionReport()
        r.collisions.append(self._make_collision(func_id="func:a.py:foo"))
        r.collisions.append(self._make_collision(func_id="func:a.py:foo"))
        grouped = r.by_func_id()
        assert "func:a.py:foo" in grouped
        assert len(grouped["func:a.py:foo"]) == 2

    def test_summary_with_collisions(self):
        r = CollisionReport()
        r.collisions.append(self._make_collision())
        s = r.summary()
        assert "1 callable collision" in s
        assert "func_id" in s.lower() or "func" in s.lower()


# ── 3. Collision detection — ASTVisitor ────────────────────────────────────────

class TestASTVisitorCollisionDetection:
    TWO_CLASS_SAME_METHOD = """
class UserService:
    def validate(self):
        pass

class AdminService:
    def validate(self):
        pass
"""

    THREE_WAY_COLLISION = """
class A:
    def process(self): pass

class B:
    def process(self): pass

def process(): pass
"""

    NO_COLLISION = """
def create(): pass
def update(): pass
def delete(): pass
"""

    def test_no_collision_produces_empty_list(self):
        _graph, visitor = _parse_source(self.NO_COLLISION)
        assert visitor.collisions == []

    def test_two_class_collision_produces_one_event(self):
        _graph, visitor = _parse_source(self.TWO_CLASS_SAME_METHOD)
        assert len(visitor.collisions) == 1

    def test_collision_fields_are_correct(self):
        _graph, visitor = _parse_source(self.TWO_CLASS_SAME_METHOD)
        c = visitor.collisions[0]
        assert c.func_id == "func:mod.py:validate"
        assert c.file_path == "mod.py"
        assert c.func_name == "validate"
        assert c.existing_qualified_name == "UserService.validate"
        assert c.incoming_qualified_name == "AdminService.validate"

    def test_three_way_collision_produces_two_events(self):
        _graph, visitor = _parse_source(self.THREE_WAY_COLLISION)
        # process(): A.process → B.process (event 1), then B.process → process (event 2)
        assert len(visitor.collisions) == 2

    def test_no_new_nodes_created_for_collision(self):
        graph, visitor = _parse_source(self.TWO_CLASS_SAME_METHOD)
        # Should have file node + class nodes + ONE func node (not two)
        func_nodes = [
            n for n, d in graph.graph.nodes(data=True)
            if d.get("type") == NodeType.FUNCTION
        ]
        assert len(func_nodes) == 1
        assert func_nodes[0] == "func:mod.py:validate"

    def test_collision_incoming_canonical_id_stored(self):
        _graph, visitor = _parse_source(self.TWO_CLASS_SAME_METHOD)
        c = visitor.collisions[0]
        assert c.incoming_canonical_id.startswith("callable:python:mod.py:AdminService.validate:")

    def test_collision_existing_canonical_id_recovered(self):
        _graph, visitor = _parse_source(self.TWO_CLASS_SAME_METHOD)
        c = visitor.collisions[0]
        # The existing node had a canonical alias from the first callable
        assert c.existing_canonical_id is not None
        assert c.existing_canonical_id.startswith("callable:python:mod.py:UserService.validate:")


# ── 4. Alias merge — both canonical aliases survive ────────────────────────────

class TestAliasMergeAfterCollision:
    SOURCE = """
class UserService:
    def validate(self):
        pass

class AdminService:
    def validate(self):
        pass
"""

    def test_both_canonical_aliases_present_after_collision(self):
        graph, _visitor = _parse_source(self.SOURCE)
        node_data = graph.graph.nodes["func:mod.py:validate"]
        aliases = node_data.get("aliases", [])
        canonical_aliases = [a for a in aliases if a.startswith("callable:")]
        assert len(canonical_aliases) == 2, (
            f"Expected 2 canonical aliases, got {canonical_aliases}"
        )

    def test_user_service_alias_survives(self):
        graph, _visitor = _parse_source(self.SOURCE)
        aliases = graph.graph.nodes["func:mod.py:validate"].get("aliases", [])
        assert any("UserService.validate" in a for a in aliases)

    def test_admin_service_alias_survives(self):
        graph, _visitor = _parse_source(self.SOURCE)
        aliases = graph.graph.nodes["func:mod.py:validate"].get("aliases", [])
        assert any("AdminService.validate" in a for a in aliases)

    def test_resolver_resolves_user_service_canonical(self):
        graph, visitor = _parse_source(self.SOURCE)
        resolver = GraphIdResolver(graph)
        user_alias = visitor.collisions[0].existing_canonical_id
        assert user_alias is not None
        resolved = resolver.resolve(user_alias)
        assert resolved == "func:mod.py:validate"

    def test_resolver_resolves_admin_service_canonical(self):
        graph, visitor = _parse_source(self.SOURCE)
        resolver = GraphIdResolver(graph)
        admin_alias = visitor.collisions[0].incoming_canonical_id
        resolved = resolver.resolve(admin_alias)
        assert resolved == "func:mod.py:validate"

    def test_three_way_collision_all_three_aliases_survive(self):
        source = """
class A:
    def process(self): pass
class B:
    def process(self): pass
def process(): pass
"""
        graph, visitor = _parse_source(source)
        aliases = graph.graph.nodes["func:mod.py:process"].get("aliases", [])
        canonical = [a for a in aliases if a.startswith("callable:")]
        assert len(canonical) == 3, f"Expected 3 canonical aliases, got {canonical}"


# ── 5. callable_collisions metadata on node ────────────────────────────────────

class TestCallableCollisionsNodeMetadata:
    SOURCE = """
class UserService:
    def validate(self):
        pass

class AdminService:
    def validate(self):
        pass
"""

    def test_callable_collisions_key_present(self):
        graph, _visitor = _parse_source(self.SOURCE)
        data = graph.graph.nodes["func:mod.py:validate"]
        assert CALLABLE_COLLISION_KEY in data

    def test_callable_collisions_has_two_entries(self):
        graph, _visitor = _parse_source(self.SOURCE)
        collisions = graph.graph.nodes["func:mod.py:validate"][CALLABLE_COLLISION_KEY]
        assert len(collisions) == 2

    def test_callable_collisions_entries_have_required_fields(self):
        graph, _visitor = _parse_source(self.SOURCE)
        collisions = graph.graph.nodes["func:mod.py:validate"][CALLABLE_COLLISION_KEY]
        for entry in collisions:
            assert "qualified_name" in entry
            assert "start_line" in entry
            assert "end_line" in entry
            assert "canonical_id" in entry

    def test_callable_collisions_qualified_names_correct(self):
        graph, _visitor = _parse_source(self.SOURCE)
        collisions = graph.graph.nodes["func:mod.py:validate"][CALLABLE_COLLISION_KEY]
        qnames = {c["qualified_name"] for c in collisions}
        assert "UserService.validate" in qnames
        assert "AdminService.validate" in qnames

    def test_no_callable_collisions_on_unique_functions(self):
        source = "def foo(): pass\ndef bar(): pass\n"
        graph, _visitor = _parse_source(source)
        for node_id, data in graph.graph.nodes(data=True):
            assert CALLABLE_COLLISION_KEY not in data, (
                f"Unexpected collision metadata on {node_id}"
            )

    def test_three_way_collision_has_three_entries(self):
        source = """
class A:
    def process(self): pass
class B:
    def process(self): pass
def process(): pass
"""
        graph, _visitor = _parse_source(source)
        collisions = graph.graph.nodes["func:mod.py:process"][CALLABLE_COLLISION_KEY]
        assert len(collisions) == 3


# ── 6. PythonGraphBuilder.collision_report ────────────────────────────────────

class TestPythonGraphBuilderCollisionReport:
    def test_collision_report_empty_for_no_collision(self, tmp_path):
        source = "def foo(): pass\ndef bar(): pass\n"
        _graph, builder = _build_graph_from_file(tmp_path, source)
        assert not builder.collision_report.has_collisions

    def test_collision_report_populated_after_build(self, tmp_path):
        source = """
class A:
    def run(self): pass
class B:
    def run(self): pass
"""
        _graph, builder = _build_graph_from_file(tmp_path, source)
        assert builder.collision_report.has_collisions
        assert builder.collision_report.total == 1

    def test_collision_report_is_collision_report_type(self, tmp_path):
        _graph, builder = _build_graph_from_file(tmp_path, "def f(): pass\n")
        assert isinstance(builder.collision_report, CollisionReport)

    def test_multiple_files_collisions_aggregated(self, tmp_path):
        (tmp_path / "a.py").write_text("class X:\n    def go(self): pass\nclass Y:\n    def go(self): pass\n")
        (tmp_path / "b.py").write_text("class P:\n    def run(self): pass\nclass Q:\n    def run(self): pass\n")
        graph = _make_graph()
        builder = PythonGraphBuilder(graph, tmp_path)
        builder.build()
        assert builder.collision_report.total == 2
        assert len(builder.collision_report.affected_files) == 2


# ── 7. GraphValidator — callable_node_collision WARNING ───────────────────────

class TestGraphValidatorCallableCollision:
    def test_no_warning_for_clean_graph(self):
        source = "def foo(): pass\ndef bar(): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        collision_warnings = [
            i for i in report.warnings
            if i.category == "callable_node_collision"
        ]
        assert collision_warnings == []

    def test_warning_emitted_for_colliding_node(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        collision_warnings = [
            i for i in report.warnings
            if i.category == "callable_node_collision"
        ]
        assert len(collision_warnings) == 1

    def test_warning_references_colliding_node_id(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        w = next(i for i in report.warnings if i.category == "callable_node_collision")
        assert w.node_id == "func:mod.py:go"

    def test_warning_message_includes_qualified_names(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        w = next(i for i in report.warnings if i.category == "callable_node_collision")
        assert "A.go" in w.message
        assert "B.go" in w.message

    def test_collision_warning_does_not_affect_is_valid(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        assert report.is_valid, "Collision warnings should not invalidate the graph"

    def test_three_way_collision_produces_one_warning(self):
        source = "class A:\n    def h(self): pass\nclass B:\n    def h(self): pass\ndef h(): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        collision_warnings = [
            i for i in report.warnings
            if i.category == "callable_node_collision"
        ]
        assert len(collision_warnings) == 1
        # Three callables listed in the message
        assert "3 distinct" in collision_warnings[0].message


# ── 8. GraphValidator — duplicate_canonical_callable_alias ERROR ──────────────

class TestGraphValidatorCanonicalAliasUniqueness:
    def test_no_error_for_unique_aliases(self):
        source = "def foo(): pass\ndef bar(): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        dup_errors = [
            i for i in report.errors
            if i.category == "duplicate_canonical_callable_alias"
        ]
        assert dup_errors == []

    def test_error_for_manually_injected_duplicate_alias(self):
        """Simulate a broken graph merge: same canonical alias on two nodes."""
        graph = _make_graph()
        alias = "callable:python:mod.py:foo:1-5"
        graph.add_node("func:mod.py:foo", NodeType.FUNCTION, {
            "name": "foo",
            "path": "mod.py",
            "language": "python",
            "qualified_name": "foo",
            "callable_kind": "module_function",
            "start_line": 1,
            "end_line": 5,
            "aliases": [alias],
        })
        # Simulate a second node that accidentally got the same canonical alias
        graph.add_node("func:mod.py:bar", NodeType.FUNCTION, {
            "name": "bar",
            "path": "mod.py",
            "language": "python",
            "qualified_name": "bar",
            "callable_kind": "module_function",
            "start_line": 1,
            "end_line": 5,
            "aliases": [alias],  # duplicate — bug!
        })
        report = GraphValidator().validate(graph)
        dup_errors = [
            i for i in report.errors
            if i.category == "duplicate_canonical_callable_alias"
        ]
        assert len(dup_errors) == 1

    def test_duplicate_error_message_includes_alias(self):
        graph = _make_graph()
        alias = "callable:python:mod.py:foo:1-5"
        for func_id in ("func:mod.py:foo", "func:mod.py:bar"):
            graph.add_node(func_id, NodeType.FUNCTION, {
                "name": func_id.split(":")[-1],
                "path": "mod.py",
                "language": "python",
                "qualified_name": func_id.split(":")[-1],
                "callable_kind": "module_function",
                "start_line": 1,
                "end_line": 5,
                "aliases": [alias],
            })
        report = GraphValidator().validate(graph)
        dup_error = next(
            i for i in report.errors
            if i.category == "duplicate_canonical_callable_alias"
        )
        assert alias in dup_error.message

    def test_collision_does_not_produce_canonical_alias_error(self):
        """
        When PythonGraphBuilder handles a collision, the same canonical alias
        must NOT appear on two distinct nodes — it stays on the single shared node.
        """
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        report = GraphValidator().validate(graph)
        dup_errors = [
            i for i in report.errors
            if i.category == "duplicate_canonical_callable_alias"
        ]
        assert dup_errors == [], (
            "Collision handling must not produce duplicate canonical alias errors — "
            "both aliases should be on the SAME node, not different nodes."
        )


# ── 9. GraphIdResolver — resolve_all ─────────────────────────────────────────

class TestGraphIdResolverResolveAll:
    def _setup(self):
        graph = _make_graph()
        graph.add_node("func:a.py:foo", NodeType.FUNCTION, {
            "name": "foo",
            "path": "a.py",
            "language": "python",
            "qualified_name": "foo",
            "callable_kind": "module_function",
            "start_line": 1,
            "end_line": 3,
            "aliases": ["callable:python:a.py:foo:1-3"],
            "rule_id": "CUSTOM-001",
        })
        graph.add_node("func:a.py:bar", NodeType.FUNCTION, {
            "name": "bar",
            "path": "a.py",
            "language": "python",
            "qualified_name": "bar",
            "callable_kind": "module_function",
            "start_line": 5,
            "end_line": 7,
            "aliases": ["callable:python:a.py:bar:5-7"],
        })
        return graph, GraphIdResolver(graph)

    def test_exact_match_returns_single_element(self):
        _graph, resolver = self._setup()
        assert resolver.resolve_all("func:a.py:foo") == ["func:a.py:foo"]

    def test_alias_match_returns_single_element(self):
        _graph, resolver = self._setup()
        result = resolver.resolve_all("callable:python:a.py:foo:1-3")
        assert result == ["func:a.py:foo"]

    def test_unknown_id_returns_empty_list(self):
        _graph, resolver = self._setup()
        assert resolver.resolve_all("func:a.py:nonexistent") == []

    def test_rule_id_match_returns_matching_node(self):
        _graph, resolver = self._setup()
        result = resolver.resolve_all("CUSTOM-001")
        assert "func:a.py:foo" in result

    def test_collision_node_both_canonical_ids_resolve_to_same_node(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        existing_alias = visitor.collisions[0].existing_canonical_id
        incoming_alias = visitor.collisions[0].incoming_canonical_id
        r1 = resolver.resolve_all(existing_alias)
        r2 = resolver.resolve_all(incoming_alias)
        assert r1 == ["func:mod.py:go"]
        assert r2 == ["func:mod.py:go"]


# ── 10. GraphIdResolver — find_callables_by_name ──────────────────────────────

class TestFindCallablesByName:
    def test_empty_graph_returns_empty(self):
        graph = _make_graph()
        resolver = GraphIdResolver(graph)
        assert resolver.find_callables_by_name("foo") == []

    def test_single_match(self):
        source = "def foo(): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        result = resolver.find_callables_by_name("foo")
        assert result == ["func:mod.py:foo"]

    def test_no_match_returns_empty(self):
        source = "def foo(): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        assert resolver.find_callables_by_name("bar") == []

    def test_collision_single_node_but_multiple_callables(self):
        """
        After a collision, find_callables_by_name returns ONE node ID because
        both callables share the same legacy node ID.  The collision metadata
        on the node signals the ambiguity.
        """
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        result = resolver.find_callables_by_name("go")
        assert len(result) == 1
        assert result[0] == "func:mod.py:go"

    def test_does_not_return_non_callable_nodes(self):
        source = "def foo(): pass\n"
        graph, _visitor = _parse_source(source)
        # Add a CLASS node named "foo" — should NOT appear in results
        graph.add_node("class:mod.py:foo", NodeType.CLASS, {"name": "foo", "path": "mod.py"})
        resolver = GraphIdResolver(graph)
        result = resolver.find_callables_by_name("foo")
        assert all("func:" in r or True for r in result)
        for r in result:
            assert graph.graph.nodes[r].get("type") in (NodeType.FUNCTION, NodeType.API)


# ── 11. GraphIdResolver — find_ambiguous_callables ────────────────────────────

class TestFindAmbiguousCallables:
    def test_empty_graph(self):
        graph = _make_graph()
        resolver = GraphIdResolver(graph)
        assert resolver.find_ambiguous_callables() == {}

    def test_all_unique_returns_empty(self):
        source = "def foo(): pass\ndef bar(): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        assert resolver.find_ambiguous_callables() == {}

    def test_collision_shows_no_ambiguity_at_node_level(self):
        """
        After collision hardening, colliding callables share one legacy node ID.
        find_ambiguous_callables returns ambiguity where distinct NODES share a name.
        When collision hardening merges into ONE node, there's no ambiguity at node level.
        """
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        ambiguous = resolver.find_ambiguous_callables()
        # Both callables merged into ONE node → name "go" maps to [one_node_id] → not ambiguous at node level
        assert "go" not in ambiguous

    def test_two_distinct_nodes_same_name_across_files(self, tmp_path):
        """
        Two files each define a function named 'helper' → two distinct nodes,
        both with name='helper' → ambiguous at node level.
        """
        (tmp_path / "a.py").write_text("def helper(): pass\n")
        (tmp_path / "b.py").write_text("def helper(): pass\n")
        graph = _make_graph()
        builder = PythonGraphBuilder(graph, tmp_path)
        builder.build()
        resolver = GraphIdResolver(graph)
        ambiguous = resolver.find_ambiguous_callables()
        assert "helper" in ambiguous
        assert len(ambiguous["helper"]) == 2


# ── 12. GraphIdResolver — find_colliding_callable_nodes ───────────────────────

class TestFindCollidingCallableNodes:
    def test_empty_graph_returns_empty(self):
        graph = _make_graph()
        resolver = GraphIdResolver(graph)
        assert resolver.find_colliding_callable_nodes() == []

    def test_no_collision_returns_empty(self):
        source = "def foo(): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        assert resolver.find_colliding_callable_nodes() == []

    def test_collision_returns_affected_node(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        colliding = resolver.find_colliding_callable_nodes()
        assert colliding == ["func:mod.py:go"]

    def test_result_is_sorted(self, tmp_path):
        source_a = "class A:\n    def x(self): pass\nclass B:\n    def x(self): pass\n"
        source_b = "class C:\n    def y(self): pass\nclass D:\n    def y(self): pass\n"
        (tmp_path / "a.py").write_text(source_a)
        (tmp_path / "b.py").write_text(source_b)
        graph = _make_graph()
        PythonGraphBuilder(graph, tmp_path).build()
        resolver = GraphIdResolver(graph)
        colliding = resolver.find_colliding_callable_nodes()
        assert colliding == sorted(colliding)

    def test_does_not_include_non_callable_nodes(self):
        graph = _make_graph()
        # Manually add a FILE node with callable_collisions (shouldn't happen, but guard)
        graph.add_node("file:a.py", NodeType.FILE, {
            "path": "a.py",
            CALLABLE_COLLISION_KEY: [{"qualified_name": "fake", "start_line": 1, "end_line": 2, "canonical_id": None}],
        })
        resolver = GraphIdResolver(graph)
        assert resolver.find_colliding_callable_nodes() == []


# ── 13. CallableMigrationReadiness ────────────────────────────────────────────

class TestCallableMigrationReadiness:
    def test_no_collisions_is_migration_ready(self):
        source = "def foo(): pass\ndef bar(): pass\n"
        graph, visitor = _parse_source(source)
        report = CollisionReport()
        readiness = _build_migration_readiness(graph, report)
        assert readiness.migration_ready
        assert readiness.total_collision_events == 0
        assert readiness.colliding_func_ids == 0

    def test_collisions_tracked_in_readiness(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, visitor = _parse_source(source)
        report = CollisionReport()
        report.collisions.extend(visitor.collisions)
        readiness = _build_migration_readiness(graph, report)
        assert readiness.total_collision_events == 1
        assert readiness.colliding_func_ids == 1

    def test_total_callables_count_correct(self):
        source = "def a(): pass\ndef b(): pass\ndef c(): pass\n"
        graph, visitor = _parse_source(source)
        report = CollisionReport()
        readiness = _build_migration_readiness(graph, report)
        assert readiness.total_callables == 3

    def test_collision_free_count_correct(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\ndef other(): pass\n"
        graph, visitor = _parse_source(source)
        report = CollisionReport()
        report.collisions.extend(visitor.collisions)
        readiness = _build_migration_readiness(graph, report)
        # 2 callables total in graph (1 colliding node + 1 unique)
        assert readiness.total_callables == 2
        assert readiness.collision_free_callables == 1  # "other" is collision-free

    def test_all_canonical_ids_unique_when_using_builder(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, visitor = _parse_source(source)
        report = CollisionReport()
        report.collisions.extend(visitor.collisions)
        readiness = _build_migration_readiness(graph, report)
        assert readiness.all_canonical_ids_unique

    def test_migration_ready_with_no_blockers(self):
        graph = _make_graph()
        report = CollisionReport()
        readiness = _build_migration_readiness(graph, report)
        assert readiness.migration_ready
        assert readiness.migration_blockers == []

    def test_summary_contains_key_stats(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, visitor = _parse_source(source)
        report = CollisionReport()
        report.collisions.extend(visitor.collisions)
        readiness = _build_migration_readiness(graph, report)
        summary = readiness.summary()
        assert "total_callables" in summary
        assert "collision_free" in summary

    def test_collision_report_migration_readiness_delegates(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, visitor = _parse_source(source)
        report = CollisionReport()
        report.collisions.extend(visitor.collisions)
        readiness = report.migration_readiness(graph)
        assert readiness is not None
        assert hasattr(readiness, "migration_ready")

    def test_duplicate_canonical_alias_adds_blocker(self):
        """Simulate broken graph: same canonical alias on two nodes → blocker."""
        graph = _make_graph()
        alias = "callable:python:mod.py:foo:1-3"
        graph.add_node("func:mod.py:foo", NodeType.FUNCTION, {
            "name": "foo", "path": "mod.py", "language": "python",
            "qualified_name": "foo", "callable_kind": "module_function",
            "start_line": 1, "end_line": 3, "aliases": [alias],
        })
        graph.add_node("func:mod.py:bar", NodeType.FUNCTION, {
            "name": "bar", "path": "mod.py", "language": "python",
            "qualified_name": "bar", "callable_kind": "module_function",
            "start_line": 1, "end_line": 3,
            "aliases": [alias],  # duplicate — bug!
        })
        report = CollisionReport()
        readiness = _build_migration_readiness(graph, report)
        assert not readiness.migration_ready
        assert len(readiness.migration_blockers) >= 1
        assert not readiness.all_canonical_ids_unique


# ── 14. Backward compatibility ────────────────────────────────────────────────

class TestBackwardCompatibility:
    def test_func_ids_unchanged_for_unique_callables(self):
        source = "def create(): pass\ndef update(): pass\ndef delete(): pass\n"
        graph, _visitor = _parse_source(source)
        for name in ("create", "update", "delete"):
            assert f"func:mod.py:{name}" in graph.graph.nodes

    def test_func_ids_unchanged_for_colliding_callables(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\n"
        graph, _visitor = _parse_source(source)
        assert "func:mod.py:go" in graph.graph.nodes

    def test_non_colliding_callable_has_no_collision_metadata(self):
        source = "class A:\n    def go(self): pass\nclass B:\n    def go(self): pass\ndef other(): pass\n"
        graph, _visitor = _parse_source(source)
        other_data = graph.graph.nodes["func:mod.py:other"]
        assert CALLABLE_COLLISION_KEY not in other_data

    def test_legacy_resolve_still_works(self):
        source = "def foo(): pass\n"
        graph, _visitor = _parse_source(source)
        resolver = GraphIdResolver(graph)
        assert resolver.resolve("func:mod.py:foo") == "func:mod.py:foo"

    def test_existing_callable_metadata_fields_still_present(self):
        source = "def foo(): pass\n"
        graph, _visitor = _parse_source(source)
        data = graph.graph.nodes["func:mod.py:foo"]
        for field in ("name", "path", "language", "qualified_name", "callable_kind", "start_line", "end_line"):
            assert field in data, f"Missing expected field: {field}"

    def test_canonical_alias_present_on_unique_callable(self):
        source = "def foo(): pass\n"
        graph, _visitor = _parse_source(source)
        aliases = graph.graph.nodes["func:mod.py:foo"].get("aliases", [])
        assert any(a.startswith("callable:") for a in aliases)


# ── 15. Edge case — API node collisions ────────────────────────────────────────

class TestAPINodeCollisions:
    def test_api_node_collision_detected(self):
        source = """
class V1Router:
    @app.get('/users')
    def list_users(self): pass

class V2Router:
    @app.get('/v2/users')
    def list_users(self): pass
"""
        graph, visitor = _parse_source(source)
        # Both produce func:mod.py:list_users
        assert len(visitor.collisions) == 1
        assert visitor.collisions[0].func_id == "func:mod.py:list_users"

    def test_nested_function_name_collision(self):
        source = """
def outer_a():
    def helper(): pass

def outer_b():
    def helper(): pass
"""
        graph, visitor = _parse_source(source)
        # Both nested `helper` functions produce func:mod.py:helper
        assert len(visitor.collisions) == 1

    def test_nested_function_canonical_aliases_survive(self):
        source = """
def outer_a():
    def helper(): pass

def outer_b():
    def helper(): pass
"""
        graph, visitor = _parse_source(source)
        aliases = graph.graph.nodes["func:mod.py:helper"].get("aliases", [])
        canonical = [a for a in aliases if a.startswith("callable:")]
        assert len(canonical) == 2
        # The qualified names encode their outer contexts
        assert any("outer_a" in a for a in canonical)
        assert any("outer_b" in a for a in canonical)
