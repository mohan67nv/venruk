"""
Phase C2.6 — Callable Identity Tests.

This module verifies every aspect of the canonical callable identity
contract introduced in Phase C2.6:

  1. GraphIdResolver.format_callable_id()
       — correct canonical ID construction
       — deterministic output (same args → same string)
       — all four callable kinds

  2. GraphIdResolver.resolve_callable()
       — finds node by canonical alias via resolve()
       — returns None when no matching alias exists
       — backward-compatible with legacy func: primary ID

  3. ASTVisitor / PythonGraphBuilder callable metadata
       — legacy primary node ID "func:<path>:<name>" unchanged
       — "language" = "python" on every FUNCTION/API node
       — "qualified_name" correct for module function
       — "qualified_name" correct for class method
       — "qualified_name" correct for nested function
       — "qualified_name" correct for method-nested function
       — "callable_kind" = MODULE_FUNCTION / METHOD / API_HANDLER / NESTED_FUNCTION
       — "start_line" and "end_line" populated
       — "aliases" list contains the canonical callable ID
       — canonical ID resolves back to the legacy node ID

  4. CallableKind constants
       — expected string values

  5. GraphValidator callable metadata INFO checks
       — FUNCTION node without callable metadata triggers INFO per missing field
       — API node without callable metadata triggers INFO per missing field
       — FUNCTION node WITH callable metadata does NOT trigger callable INFO
       — Validation remains non-blocking (is_valid unchanged)
       — Other node types (FILE, CLASS, VULNERABILITY) do not trigger callable INFO
       — INFO category is "missing_callable_metadata"

  6. Backward compatibility
       — all B1 node IDs remain identical after C2.6
       — aliases list does not replace the legacy primary ID
       — existing CALLS edges are resolved by the same legacy node IDs

  7. Determinism
       — format_callable_id with identical args always returns same string
       — PythonGraphBuilder produces identical graphs for identical source code
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.graph_schema import CALLABLE_ID_PREFIX, CallableKind
from codecto.intelligence.graph_validation import GraphValidator


# ── Shared helpers ─────────────────────────────────────────────────────────────

def _build(source: str, tmp_path: Path) -> KnowledgeGraph:
    """Write *source* to ``mod.py`` in *tmp_path*, parse it, return the graph."""
    (tmp_path / "mod.py").write_text(source)
    from codecto.intelligence.ast_builder import PythonGraphBuilder
    kg = KnowledgeGraph()
    PythonGraphBuilder(kg, tmp_path).build()
    return kg


def _node(kg: KnowledgeGraph, node_id: str) -> dict:
    """Return the property dict for *node_id*, asserting it exists."""
    assert node_id in kg.graph, f"Expected node '{node_id}' in graph"
    return dict(kg.graph.nodes[node_id])


# ── 1. GraphIdResolver.format_callable_id() ───────────────────────────────────

class TestFormatCallableId:

    def test_module_function_format(self) -> None:
        result = GraphIdResolver.format_callable_id(
            "python", "src/api/users.py", "create_user", 10, 25
        )
        assert result == "callable:python:src/api/users.py:create_user:10-25"

    def test_class_method_format(self) -> None:
        result = GraphIdResolver.format_callable_id(
            "python", "src/services/user.py", "UserService.validate", 40, 58
        )
        assert result == "callable:python:src/services/user.py:UserService.validate:40-58"

    def test_nested_function_format(self) -> None:
        result = GraphIdResolver.format_callable_id(
            "python", "src/tasks/report.py", "generate.<locals>.format_row", 88, 94
        )
        assert result == "callable:python:src/tasks/report.py:generate.<locals>.format_row:88-94"

    def test_api_handler_format(self) -> None:
        result = GraphIdResolver.format_callable_id(
            "python", "src/api/routes.py", "get_items", 5, 12
        )
        assert result == "callable:python:src/api/routes.py:get_items:5-12"

    def test_starts_with_callable_prefix(self) -> None:
        result = GraphIdResolver.format_callable_id("python", "a.py", "foo", 1, 5)
        assert result.startswith(CALLABLE_ID_PREFIX + ":")

    def test_deterministic_same_args_same_output(self) -> None:
        args = ("python", "src/mod.py", "MyClass.my_method", 20, 30)
        assert GraphIdResolver.format_callable_id(*args) == GraphIdResolver.format_callable_id(*args)

    def test_single_line_callable(self) -> None:
        result = GraphIdResolver.format_callable_id("python", "utils.py", "noop", 7, 7)
        assert result == "callable:python:utils.py:noop:7-7"

    def test_language_segment_is_included(self) -> None:
        result = GraphIdResolver.format_callable_id("python", "a.py", "foo", 1, 2)
        assert ":python:" in result

    def test_qualified_name_with_dunder(self) -> None:
        result = GraphIdResolver.format_callable_id(
            "python", "service.py", "Service.__init__", 5, 10
        )
        assert "Service.__init__" in result

    def test_span_encoded_with_dash(self) -> None:
        result = GraphIdResolver.format_callable_id("python", "a.py", "run", 3, 9)
        assert result.endswith("3-9")


# ── 2. GraphIdResolver.resolve_callable() ────────────────────────────────────

class TestResolveCallable:

    def test_resolves_node_via_canonical_alias(self, tmp_path: Path) -> None:
        kg = _build("def my_func():\n    pass\n", tmp_path)
        func_id = "func:mod.py:my_func"
        props = _node(kg, func_id)

        start = props["start_line"]
        end = props["end_line"]

        resolver = GraphIdResolver(kg)
        result = resolver.resolve_callable("python", "mod.py", "my_func", start, end)
        assert result == func_id

    def test_returns_none_for_unknown_callable(self, tmp_path: Path) -> None:
        kg = _build("def real_func():\n    pass\n", tmp_path)
        resolver = GraphIdResolver(kg)
        result = resolver.resolve_callable("python", "mod.py", "ghost", 1, 5)
        assert result is None

    def test_resolve_callable_matches_format_callable_id(self, tmp_path: Path) -> None:
        kg = _build("def run():\n    pass\n", tmp_path)
        func_id = "func:mod.py:run"
        props = _node(kg, func_id)
        canonical = GraphIdResolver.format_callable_id(
            "python", "mod.py", "run", props["start_line"], props["end_line"]
        )
        # resolve() finds the canonical form because it's in aliases
        resolver = GraphIdResolver(kg)
        assert resolver.resolve(canonical) == func_id

    def test_legacy_func_id_still_resolves_directly(self, tmp_path: Path) -> None:
        kg = _build("def helper():\n    pass\n", tmp_path)
        resolver = GraphIdResolver(kg)
        # Legacy exact-match still works — canonical is only in aliases
        assert resolver.resolve("func:mod.py:helper") == "func:mod.py:helper"


# ── 3. ASTVisitor / PythonGraphBuilder callable metadata ─────────────────────

class TestCallableMetadata:

    # ── Primary ID unchanged ─────────────────────────────────────────────────

    def test_module_function_primary_id_unchanged(self, tmp_path: Path) -> None:
        kg = _build("def my_func():\n    pass\n", tmp_path)
        assert "func:mod.py:my_func" in kg.graph

    def test_class_method_primary_id_unchanged(self, tmp_path: Path) -> None:
        kg = _build("class Svc:\n    def handle(self):\n        pass\n", tmp_path)
        assert "func:mod.py:handle" in kg.graph

    def test_api_handler_primary_id_unchanged(self, tmp_path: Path) -> None:
        kg = _build(
            "@app.get('/items')\ndef get_items():\n    pass\n", tmp_path
        )
        assert "func:mod.py:get_items" in kg.graph

    def test_nested_function_primary_id_unchanged(self, tmp_path: Path) -> None:
        src = "def outer():\n    def inner():\n        pass\n"
        kg = _build(src, tmp_path)
        assert "func:mod.py:inner" in kg.graph

    # ── language field ───────────────────────────────────────────────────────

    def test_module_function_language_is_python(self, tmp_path: Path) -> None:
        kg = _build("def foo():\n    pass\n", tmp_path)
        assert _node(kg, "func:mod.py:foo")["language"] == "python"

    def test_class_method_language_is_python(self, tmp_path: Path) -> None:
        kg = _build("class A:\n    def bar(self):\n        pass\n", tmp_path)
        assert _node(kg, "func:mod.py:bar")["language"] == "python"

    def test_api_handler_language_is_python(self, tmp_path: Path) -> None:
        kg = _build("@app.get('/')\ndef root():\n    pass\n", tmp_path)
        assert _node(kg, "func:mod.py:root")["language"] == "python"

    # ── qualified_name field ─────────────────────────────────────────────────

    def test_module_function_qualified_name_is_bare_name(self, tmp_path: Path) -> None:
        kg = _build("def create_user():\n    pass\n", tmp_path)
        assert _node(kg, "func:mod.py:create_user")["qualified_name"] == "create_user"

    def test_class_method_qualified_name_has_class_prefix(self, tmp_path: Path) -> None:
        kg = _build("class UserService:\n    def validate(self):\n        pass\n", tmp_path)
        assert _node(kg, "func:mod.py:validate")["qualified_name"] == "UserService.validate"

    def test_nested_function_qualified_name_has_locals_marker(self, tmp_path: Path) -> None:
        src = "def outer():\n    def inner():\n        pass\n"
        kg = _build(src, tmp_path)
        assert _node(kg, "func:mod.py:inner")["qualified_name"] == "outer.<locals>.inner"

    def test_method_nested_function_qualified_name(self, tmp_path: Path) -> None:
        src = (
            "class Processor:\n"
            "    def run(self):\n"
            "        def helper():\n"
            "            pass\n"
        )
        kg = _build(src, tmp_path)
        assert _node(kg, "func:mod.py:helper")["qualified_name"] == "Processor.run.<locals>.helper"

    def test_api_handler_qualified_name_is_bare_name_at_module_level(
        self, tmp_path: Path
    ) -> None:
        kg = _build("@app.get('/v1')\ndef list_items():\n    pass\n", tmp_path)
        assert _node(kg, "func:mod.py:list_items")["qualified_name"] == "list_items"

    # ── callable_kind field ──────────────────────────────────────────────────

    def test_module_function_callable_kind(self, tmp_path: Path) -> None:
        kg = _build("def top_level():\n    pass\n", tmp_path)
        assert _node(kg, "func:mod.py:top_level")["callable_kind"] == CallableKind.MODULE_FUNCTION

    def test_class_method_callable_kind(self, tmp_path: Path) -> None:
        kg = _build("class S:\n    def method(self):\n        pass\n", tmp_path)
        assert _node(kg, "func:mod.py:method")["callable_kind"] == CallableKind.METHOD

    def test_api_handler_callable_kind(self, tmp_path: Path) -> None:
        kg = _build("@router.post('/create')\ndef create():\n    pass\n", tmp_path)
        assert _node(kg, "func:mod.py:create")["callable_kind"] == CallableKind.API_HANDLER

    def test_nested_function_callable_kind(self, tmp_path: Path) -> None:
        src = "def outer():\n    def nested():\n        pass\n"
        kg = _build(src, tmp_path)
        assert _node(kg, "func:mod.py:nested")["callable_kind"] == CallableKind.NESTED_FUNCTION

    # ── start_line / end_line fields ─────────────────────────────────────────

    def test_start_line_populated(self, tmp_path: Path) -> None:
        kg = _build("def func_a():\n    pass\n", tmp_path)
        props = _node(kg, "func:mod.py:func_a")
        assert "start_line" in props
        assert props["start_line"] == 1

    def test_end_line_populated(self, tmp_path: Path) -> None:
        kg = _build("def func_b():\n    x = 1\n    return x\n", tmp_path)
        props = _node(kg, "func:mod.py:func_b")
        assert "end_line" in props
        assert props["end_line"] >= props["start_line"]

    def test_multiline_function_end_line_gt_start_line(self, tmp_path: Path) -> None:
        src = (
            "def long_func():\n"
            "    a = 1\n"
            "    b = 2\n"
            "    c = 3\n"
            "    return a + b + c\n"
        )
        kg = _build(src, tmp_path)
        props = _node(kg, "func:mod.py:long_func")
        assert props["end_line"] > props["start_line"]

    def test_class_second_method_start_line_gt_first(self, tmp_path: Path) -> None:
        src = (
            "class Service:\n"
            "    def first(self):\n"
            "        pass\n"
            "\n"
            "    def second(self):\n"
            "        pass\n"
        )
        kg = _build(src, tmp_path)
        first_start = _node(kg, "func:mod.py:first")["start_line"]
        second_start = _node(kg, "func:mod.py:second")["start_line"]
        assert second_start > first_start

    # ── aliases field ────────────────────────────────────────────────────────

    def test_aliases_field_exists(self, tmp_path: Path) -> None:
        kg = _build("def fn():\n    pass\n", tmp_path)
        props = _node(kg, "func:mod.py:fn")
        assert "aliases" in props
        assert isinstance(props["aliases"], list)

    def test_aliases_contains_canonical_callable_id(self, tmp_path: Path) -> None:
        kg = _build("def greet():\n    pass\n", tmp_path)
        props = _node(kg, "func:mod.py:greet")
        canonical = GraphIdResolver.format_callable_id(
            "python", "mod.py", "greet", props["start_line"], props["end_line"]
        )
        assert canonical in props["aliases"]

    def test_aliases_canonical_id_starts_with_callable_prefix(
        self, tmp_path: Path
    ) -> None:
        kg = _build("def handler():\n    pass\n", tmp_path)
        aliases = _node(kg, "func:mod.py:handler")["aliases"]
        assert all(a.startswith(CALLABLE_ID_PREFIX + ":") for a in aliases)

    def test_canonical_alias_resolves_to_legacy_primary_id(self, tmp_path: Path) -> None:
        kg = _build("def process():\n    pass\n", tmp_path)
        props = _node(kg, "func:mod.py:process")
        canonical = props["aliases"][0]

        resolver = GraphIdResolver(kg)
        resolved = resolver.resolve(canonical)
        assert resolved == "func:mod.py:process"

    def test_class_method_canonical_alias_contains_qualified_name(
        self, tmp_path: Path
    ) -> None:
        kg = _build("class Repo:\n    def save(self):\n        pass\n", tmp_path)
        aliases = _node(kg, "func:mod.py:save")["aliases"]
        assert any("Repo.save" in a for a in aliases)

    def test_nested_function_canonical_alias_contains_locals(
        self, tmp_path: Path
    ) -> None:
        src = "def outer():\n    def inner():\n        pass\n"
        kg = _build(src, tmp_path)
        aliases = _node(kg, "func:mod.py:inner")["aliases"]
        assert any("<locals>" in a for a in aliases)


# ── 4. CallableKind constants ─────────────────────────────────────────────────

class TestCallableKindConstants:

    def test_module_function_value(self) -> None:
        assert CallableKind.MODULE_FUNCTION == "module_function"

    def test_method_value(self) -> None:
        assert CallableKind.METHOD == "method"

    def test_api_handler_value(self) -> None:
        assert CallableKind.API_HANDLER == "api_handler"

    def test_nested_function_value(self) -> None:
        assert CallableKind.NESTED_FUNCTION == "nested_function"

    def test_all_values_are_strings(self) -> None:
        for kind in (
            CallableKind.MODULE_FUNCTION,
            CallableKind.METHOD,
            CallableKind.API_HANDLER,
            CallableKind.NESTED_FUNCTION,
        ):
            assert isinstance(kind, str)


# ── 5. GraphValidator callable metadata INFO checks ──────────────────────────

class TestGraphValidatorCallableMetadata:

    def test_function_node_without_metadata_triggers_info(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("func:a.py:foo", NodeType.FUNCTION, {"name": "foo", "path": "a.py"})
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos if i.category == "missing_callable_metadata"
        ]
        assert len(callable_infos) > 0

    def test_function_node_without_metadata_info_per_missing_field(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("func:a.py:foo", NodeType.FUNCTION, {"name": "foo", "path": "a.py"})
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos
            if i.category == "missing_callable_metadata" and i.node_id == "func:a.py:foo"
        ]
        # Five callable metadata fields should each produce one INFO
        assert len(callable_infos) == 5

    def test_api_node_without_metadata_triggers_info(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("func:api.py:get_items", NodeType.API, {
            "name": "get_items", "path": "api.py",
            "api_method": "GET", "api_route": "/items",
        })
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos if i.category == "missing_callable_metadata"
        ]
        assert len(callable_infos) > 0

    def test_function_node_with_full_metadata_no_callable_info(self, tmp_path: Path) -> None:
        kg = _build("def complete():\n    pass\n", tmp_path)
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos
            if i.category == "missing_callable_metadata"
        ]
        assert callable_infos == []

    def test_file_node_does_not_trigger_callable_info(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:a.py", NodeType.FILE, {"path": "a.py"})
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos if i.category == "missing_callable_metadata"
        ]
        assert callable_infos == []

    def test_class_node_does_not_trigger_callable_info(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("class:a.py:MyClass", NodeType.CLASS, {"name": "MyClass", "path": "a.py"})
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos if i.category == "missing_callable_metadata"
        ]
        assert callable_infos == []

    def test_vulnerability_node_does_not_trigger_callable_info(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("FIND-001", NodeType.VULNERABILITY, {"rule_id": "R-001"})
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos if i.category == "missing_callable_metadata"
        ]
        assert callable_infos == []

    def test_validation_is_non_blocking_is_valid_unchanged(self) -> None:
        kg = KnowledgeGraph()
        # Node with no callable metadata but HAS required 'type' — must remain is_valid
        kg.add_node("func:a.py:foo", NodeType.FUNCTION, {"name": "foo"})
        report = GraphValidator().validate(kg)
        assert report.is_valid  # INFO issues do not affect is_valid

    def test_callable_info_category_key_is_correct(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("func:x.py:bar", NodeType.FUNCTION, {"name": "bar", "path": "x.py"})
        report = GraphValidator().validate(kg)
        categories = {i.category for i in report.infos}
        assert "missing_callable_metadata" in categories

    def test_callable_info_includes_node_id(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("func:y.py:baz", NodeType.FUNCTION, {"name": "baz"})
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos if i.category == "missing_callable_metadata"
        ]
        assert all(i.node_id == "func:y.py:baz" for i in callable_infos)

    def test_ast_built_graph_passes_validator_no_errors(self, tmp_path: Path) -> None:
        kg = _build(
            "class Service:\n"
            "    def process(self):\n"
            "        def helper():\n"
            "            pass\n",
            tmp_path,
        )
        report = GraphValidator().validate(kg)
        assert report.is_valid

    def test_ast_built_graph_no_callable_info(self, tmp_path: Path) -> None:
        kg = _build("def run():\n    pass\n", tmp_path)
        report = GraphValidator().validate(kg)
        callable_infos = [
            i for i in report.infos if i.category == "missing_callable_metadata"
        ]
        assert callable_infos == []

    def test_validator_does_not_mutate_graph(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("func:z.py:fn", NodeType.FUNCTION, {"name": "fn"})
        nodes_before = list(kg.graph.nodes)
        edges_before = list(kg.graph.edges)
        GraphValidator().validate(kg)
        assert list(kg.graph.nodes) == nodes_before
        assert list(kg.graph.edges) == edges_before


# ── 6. Backward compatibility ─────────────────────────────────────────────────

class TestBackwardCompatibility:

    def test_all_b1_func_node_ids_present(self, tmp_path: Path) -> None:
        src = (
            "class Svc:\n"
            "    def handle(self):\n"
            "        pass\n"
            "\n"
            "def top():\n"
            "    pass\n"
        )
        kg = _build(src, tmp_path)
        assert "func:mod.py:handle" in kg.graph
        assert "func:mod.py:top" in kg.graph

    def test_contains_edge_uses_legacy_func_id(self, tmp_path: Path) -> None:
        kg = _build("def run():\n    pass\n", tmp_path)
        assert kg.graph.has_edge("file:mod.py", "func:mod.py:run")

    def test_class_contains_method_uses_legacy_func_id(self, tmp_path: Path) -> None:
        kg = _build("class S:\n    def go(self):\n        pass\n", tmp_path)
        assert kg.graph.has_edge("class:mod.py:S", "func:mod.py:go")

    def test_calls_edge_uses_legacy_func_id(self, tmp_path: Path) -> None:
        src = "def callee():\n    pass\n\ndef caller():\n    callee()\n"
        kg = _build(src, tmp_path)
        assert kg.graph.has_edge("func:mod.py:caller", "func:mod.py:callee")
        edge_data = kg.graph.edges["func:mod.py:caller", "func:mod.py:callee"]
        assert edge_data["type"] == EdgeType.CALLS

    def test_api_node_type_still_api(self, tmp_path: Path) -> None:
        kg = _build("@app.get('/x')\ndef endpoint():\n    pass\n", tmp_path)
        assert kg.graph.nodes["func:mod.py:endpoint"]["type"] == NodeType.API

    def test_regular_function_node_type_still_function(self, tmp_path: Path) -> None:
        kg = _build("def helper():\n    pass\n", tmp_path)
        assert kg.graph.nodes["func:mod.py:helper"]["type"] == NodeType.FUNCTION

    def test_format_func_id_matches_primary_node_id(self, tmp_path: Path) -> None:
        kg = _build("def service():\n    pass\n", tmp_path)
        expected = GraphIdResolver.format_func_id("mod.py", "service")
        assert expected in kg.graph
        assert expected == "func:mod.py:service"

    def test_canonical_id_NOT_the_primary_node_id(self, tmp_path: Path) -> None:
        kg = _build("def fn():\n    pass\n", tmp_path)
        props = _node(kg, "func:mod.py:fn")
        canonical = props["aliases"][0]
        # Canonical is an ALIAS not the primary node
        assert canonical not in kg.graph  # not a standalone node ID
        assert "func:mod.py:fn" in kg.graph


# ── 7. Determinism ───────────────────────────────────────────────────────────

class TestDeterminism:

    def test_format_callable_id_same_args_same_result(self) -> None:
        for _ in range(3):
            a = GraphIdResolver.format_callable_id("python", "src/a.py", "MyClass.method", 5, 10)
            b = GraphIdResolver.format_callable_id("python", "src/a.py", "MyClass.method", 5, 10)
            assert a == b

    def test_two_graph_builds_same_source_same_canonical_aliases(
        self, tmp_path: Path
    ) -> None:
        src = "def worker():\n    pass\n"
        run1 = tmp_path / "run1"
        run2 = tmp_path / "run2"
        run1.mkdir()
        run2.mkdir()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        (run1 / "mod.py").write_text(src)
        kg1 = KnowledgeGraph()
        PythonGraphBuilder(kg1, run1).build()

        (run2 / "mod.py").write_text(src)
        kg2 = KnowledgeGraph()
        PythonGraphBuilder(kg2, run2).build()

        aliases1 = kg1.graph.nodes["func:mod.py:worker"]["aliases"]
        aliases2 = kg2.graph.nodes["func:mod.py:worker"]["aliases"]
        assert aliases1 == aliases2

    def test_two_functions_same_name_different_files_different_canonical_ids(
        self, tmp_path: Path
    ) -> None:
        src = "def process():\n    pass\n"
        (tmp_path / "a.py").write_text(src)
        (tmp_path / "b.py").write_text(src)
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        kg = KnowledgeGraph()
        PythonGraphBuilder(kg, tmp_path).build()

        aliases_a = kg.graph.nodes["func:a.py:process"]["aliases"]
        aliases_b = kg.graph.nodes["func:b.py:process"]["aliases"]
        assert aliases_a != aliases_b
        # Both start with callable: prefix
        assert aliases_a[0].startswith(CALLABLE_ID_PREFIX + ":")
        assert aliases_b[0].startswith(CALLABLE_ID_PREFIX + ":")
