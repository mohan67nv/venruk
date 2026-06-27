"""
Tests for venruk.cli.commands.attack_path — P0.3 canonical contract.

These tests verify:
  - attack_path.py does NOT import ReachabilityEngine (static import check).
  - attack_path.py does NOT import GraphIdResolver (static import check).
  - attack_path.py does NOT import Orchestrator (static import check).
  - The command imports ScanService and find_finding (positive contract).
  - _short_label() produces sensible display tokens.
  - _edge_icon() maps known edge types to expected icons.
  - No direct graph traversal exists in the module.

Integration-level invocation tests are out of scope here because the CLI
requires a full file system scan.  Those belong in the integration suite.
"""

from __future__ import annotations

import importlib
import inspect

import pytest


# ── Import-level static contracts ─────────────────────────────────────────────

class TestAttackPathImportContracts:
    """Verify that legacy imports have been removed and canonical ones are present."""

    @pytest.fixture(autouse=True)
    def _module(self):
        import venruk.cli.commands.attack_path as mod
        self.mod = mod

    def test_no_reachability_engine_import(self) -> None:
        """ReachabilityEngine must not appear in the attack_path module."""
        assert not hasattr(self.mod, "ReachabilityEngine"), (
            "attack_path.py must not import ReachabilityEngine after P0.3"
        )

    def test_no_graph_id_resolver_import(self) -> None:
        """GraphIdResolver must not appear in the attack_path module."""
        assert not hasattr(self.mod, "GraphIdResolver"), (
            "attack_path.py must not import GraphIdResolver after P0.3"
        )

    def test_no_orchestrator_import(self) -> None:
        """Orchestrator must not appear in the attack_path module."""
        assert not hasattr(self.mod, "Orchestrator"), (
            "attack_path.py must not import Orchestrator after P0.3"
        )

    def test_no_node_type_import(self) -> None:
        """NodeType is no longer needed — graph traversal removed."""
        assert not hasattr(self.mod, "NodeType"), (
            "attack_path.py must not import NodeType after P0.3 (no raw graph access)"
        )

    def test_scan_service_is_not_imported(self) -> None:
        """ScanService must NOT be imported after GA-4C migration — consumers use the provider."""
        assert not hasattr(self.mod, "ScanService"), (
            "GA-4C: attack_path.py must not import ScanService. "
            "Use IntelligenceContextProvider instead."
        )

    def test_find_finding_is_imported(self) -> None:
        """find_finding must be the canonical resolution helper."""
        assert hasattr(self.mod, "find_finding")

    def test_source_contains_no_reachability_engine_string(self) -> None:
        """Executable code must not reference ReachabilityEngine (docstring mentions are ok)."""
        src = inspect.getsource(self.mod)
        # Strip the module-level docstring before checking — docstrings may mention
        # removed modules for migration documentation purposes.
        import ast
        tree = ast.parse(src)
        # Walk all Import / ImportFrom nodes; none must reference ReachabilityEngine
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module = getattr(node, "module", "") or ""
                names = [alias.name for alias in node.names]
                assert "ReachabilityEngine" not in module
                assert not any("ReachabilityEngine" in n for n in names), (
                    "attack_path.py must not import ReachabilityEngine after P0.3"
                )

    def test_source_contains_no_graph_id_resolver_string(self) -> None:
        """Executable code must not import GraphIdResolver."""
        src = inspect.getsource(self.mod)
        import ast
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module = getattr(node, "module", "") or ""
                names = [alias.name for alias in node.names]
                assert "GraphIdResolver" not in module
                assert not any("GraphIdResolver" in n for n in names)

    def test_source_contains_no_orchestrator_string(self) -> None:
        """Executable code must not import Orchestrator."""
        src = inspect.getsource(self.mod)
        import ast
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module = getattr(node, "module", "") or ""
                names = [alias.name for alias in node.names]
                assert "Orchestrator" not in module
                assert not any("Orchestrator" in n for n in names)

    def test_source_contains_no_all_simple_paths(self) -> None:
        """nx.all_simple_paths must not be called directly in the CLI."""
        src = inspect.getsource(self.mod)
        assert "all_simple_paths" not in src

    def test_source_contains_no_nx_has_path(self) -> None:
        src = inspect.getsource(self.mod)
        assert "nx.has_path" not in src

    def test_source_uses_intelligence_context_provider(self) -> None:
        """The CLI must use IntelligenceContextProvider (GA-4C migration)."""
        src = inspect.getsource(self.mod)
        assert "IntelligenceContextProvider" in src, (
            "GA-4C: attack_path.py must use IntelligenceContextProvider, not ScanService.last_context"
        )


# ── Unit tests for pure helpers ────────────────────────────────────────────────

class TestShortLabel:
    """_short_label() must produce readable, short display tokens."""

    @pytest.fixture(autouse=True)
    def _helpers(self):
        from venruk.cli.commands.attack_path import _short_label
        self.short_label = _short_label

    def test_callable_id_returns_name(self) -> None:
        nid = "callable:python:src/api/routes.py:get_users:10-25"
        assert self.short_label(nid) == "get_users"

    def test_func_id_returns_name(self) -> None:
        nid = "func:src/api/routes.py:handler"
        assert self.short_label(nid) == "handler"

    def test_file_id_returns_filename(self) -> None:
        nid = "file:src/api/routes.py"
        assert self.short_label(nid) == "routes.py"

    def test_unknown_format_returns_last_segment(self) -> None:
        nid = "something:else:name"
        assert self.short_label(nid) == "name"

    def test_plain_string_returned_as_is(self) -> None:
        nid = "simple"
        assert self.short_label(nid) == "simple"

    def test_callable_with_qualified_name(self) -> None:
        nid = "callable:python:src/svc.py:MyService.validate:40-58"
        assert self.short_label(nid) == "MyService.validate"


class TestEdgeIcon:
    """_edge_icon() must map known edge types and default gracefully."""

    @pytest.fixture(autouse=True)
    def _helpers(self):
        from venruk.cli.commands.attack_path import _edge_icon
        self.edge_icon = _edge_icon

    def test_api_edge(self) -> None:
        assert self.edge_icon("API") == "🚪"

    def test_calls_edge(self) -> None:
        assert self.edge_icon("CALLS") == "⚙️ "

    def test_contains_edge(self) -> None:
        assert self.edge_icon("CONTAINS") == "📦"

    def test_case_insensitive(self) -> None:
        assert self.edge_icon("calls") == self.edge_icon("CALLS")

    def test_unknown_edge_returns_default_icon(self) -> None:
        icon = self.edge_icon("UNKNOWN_EDGE_TYPE")
        assert icon == "📄"
