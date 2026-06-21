"""
Contract tests for GraphIdResolver.

Phase A — Knowledge Graph Hardening Roadmap.

These tests verify:
  - Static ID builders produce the exact legacy strings.
  - Resolution chain: exact match → rule_id search → aliases search → None.
  - Convenience resolvers (resolve_file, resolve_func, resolve_class).
  - resolve_finding_by_rule_id scans rule_id attributes.
  - resolve_all_by_type returns correct node IDs.
  - resolve_all_by_source filters by the optional source property.
  - node_data() combines resolution and data lookup.
  - can_resolve() reflects resolution success/failure.
  - known_prefix_for() correctly identifies legacy ID prefixes.
  - None returned (never raises) when ID cannot be resolved.
"""

from __future__ import annotations

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanResult,
    Severity,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.graph_schema import LEGACY_ID_PREFIXES


# ── Helpers ────────────────────────────────────────────────────────────────────

def _make_kg_with_nodes() -> KnowledgeGraph:
    kg = KnowledgeGraph()
    kg.add_node("file:src/app.py", NodeType.FILE, {
        "path": "src/app.py",
        "source": "ast",
    })
    kg.add_node("func:src/app.py:run", NodeType.FUNCTION, {
        "name": "run",
        "source": "ast",
    })
    kg.add_node("class:src/app.py:App", NodeType.CLASS, {
        "name": "App",
        "source": "ast",
    })
    kg.add_node("team:@backend", NodeType.TEAM, {
        "name": "@backend",
        "source": "ownership",
    })
    kg.add_node("FIND-001", NodeType.VULNERABILITY, {
        "rule_id": "SAST-001",
        "title": "SQL Injection",
        "source": "scanner",
    })
    kg.add_node("FIND-002", NodeType.SECRET, {
        "rule_id": "SECRET_HARDCODED",
        "title": "Hardcoded password",
        "aliases": ["legacy-find-002", "FIND-002"],
        "source": "scanner",
    })
    kg.add_edge("file:src/app.py", "FIND-001", EdgeType.CONTAINS)
    return kg


# ── Static ID builder tests ───────────────────────────────────────────────────

class TestStaticIdBuilders:
    def test_format_file_id(self) -> None:
        assert GraphIdResolver.format_file_id("src/app.py") == "file:src/app.py"

    def test_format_file_id_nested(self) -> None:
        assert GraphIdResolver.format_file_id("a/b/c.py") == "file:a/b/c.py"

    def test_format_func_id(self) -> None:
        assert GraphIdResolver.format_func_id("src/app.py", "run") == "func:src/app.py:run"

    def test_format_func_id_special_chars_in_name(self) -> None:
        result = GraphIdResolver.format_func_id("src/app.py", "__init__")
        assert result == "func:src/app.py:__init__"

    def test_format_class_id(self) -> None:
        assert GraphIdResolver.format_class_id("src/app.py", "MyClass") == "class:src/app.py:MyClass"

    def test_format_team_id(self) -> None:
        assert GraphIdResolver.format_team_id("@backend") == "team:@backend"

    def test_format_team_id_plain_name(self) -> None:
        assert GraphIdResolver.format_team_id("security") == "team:security"

    def test_builders_are_static_no_instance_required(self) -> None:
        # Must not require a graph instance
        assert GraphIdResolver.format_file_id("x.py") == "file:x.py"


# ── known_prefix_for ───────────────────────────────────────────────────────────

class TestKnownPrefixFor:
    def test_recognises_file_prefix(self) -> None:
        desc = GraphIdResolver.known_prefix_for("file:src/app.py")
        assert desc is not None
        assert "file" in desc.lower()

    def test_recognises_func_prefix(self) -> None:
        desc = GraphIdResolver.known_prefix_for("func:src/app.py:run")
        assert desc is not None
        assert "func" in desc.lower()

    def test_recognises_class_prefix(self) -> None:
        desc = GraphIdResolver.known_prefix_for("class:src/app.py:MyClass")
        assert desc is not None

    def test_recognises_team_prefix(self) -> None:
        desc = GraphIdResolver.known_prefix_for("team:@backend")
        assert desc is not None

    def test_returns_none_for_finding_id(self) -> None:
        # Finding IDs have no prefix — this should return None
        desc = GraphIdResolver.known_prefix_for("FIND-001")
        assert desc is None

    def test_returns_none_for_unknown_prefix(self) -> None:
        desc = GraphIdResolver.known_prefix_for("xyz:unknown/path")
        assert desc is None

    def test_all_legacy_prefixes_recognised(self) -> None:
        # Every key in LEGACY_ID_PREFIXES must be recognised
        samples = {
            "file": "file:src/app.py",
            "func": "func:src/app.py:fn",
            "class": "class:src/app.py:Cls",
            "team": "team:@dev",
        }
        for prefix, sample in samples.items():
            assert GraphIdResolver.known_prefix_for(sample) is not None, (
                f"Prefix '{prefix}' not recognised by known_prefix_for()"
            )


# ── Resolution chain ──────────────────────────────────────────────────────────

class TestResolveExactMatch:
    def test_exact_node_id_resolves(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve("file:src/app.py") == "file:src/app.py"

    def test_exact_finding_id_resolves(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve("FIND-001") == "FIND-001"

    def test_unknown_exact_id_returns_none(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve("file:does-not-exist.py") is None

    def test_empty_string_returns_none(self) -> None:
        kg = KnowledgeGraph()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve("") is None

    def test_empty_graph_returns_none(self) -> None:
        kg = KnowledgeGraph()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve("file:src/app.py") is None


class TestResolveByRuleId:
    def test_finds_node_by_rule_id(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        result = resolver.resolve("SAST-001")
        assert result == "FIND-001"

    def test_finds_secret_node_by_rule_id(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        result = resolver.resolve("SECRET_HARDCODED")
        assert result == "FIND-002"

    def test_nonexistent_rule_id_returns_none(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve("NONEXISTENT-RULE") is None


class TestResolveByAlias:
    def test_finds_node_by_alias(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        result = resolver.resolve("legacy-find-002")
        assert result == "FIND-002"

    def test_exact_id_in_aliases_list_resolves(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        # "FIND-002" is listed in its own aliases
        result = resolver.resolve("FIND-002")
        # Exact match takes priority (step 1)
        assert result == "FIND-002"

    def test_alias_not_present_returns_none(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve("totally-unknown-alias") is None

    def test_node_without_aliases_property_not_confused(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:x.py", NodeType.FILE, {"path": "x.py"})
        resolver = GraphIdResolver(kg)
        # "my-alias" should not resolve since node has no aliases
        assert resolver.resolve("my-alias") is None


# ── can_resolve ────────────────────────────────────────────────────────────────

class TestCanResolve:
    def test_returns_true_for_known_id(self) -> None:
        kg = _make_kg_with_nodes()
        assert GraphIdResolver(kg).can_resolve("FIND-001") is True

    def test_returns_false_for_unknown_id(self) -> None:
        kg = _make_kg_with_nodes()
        assert GraphIdResolver(kg).can_resolve("does-not-exist") is False

    def test_returns_true_for_rule_id(self) -> None:
        kg = _make_kg_with_nodes()
        assert GraphIdResolver(kg).can_resolve("SAST-001") is True

    def test_returns_true_for_alias(self) -> None:
        kg = _make_kg_with_nodes()
        assert GraphIdResolver(kg).can_resolve("legacy-find-002") is True


# ── Convenience resolvers ─────────────────────────────────────────────────────

class TestResolveFile:
    def test_resolves_existing_file(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_file("src/app.py") == "file:src/app.py"

    def test_returns_none_for_missing_file(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_file("no/such/file.py") is None


class TestResolveFunc:
    def test_resolves_existing_function(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_func("src/app.py", "run") == "func:src/app.py:run"

    def test_returns_none_for_missing_function(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_func("src/app.py", "nonexistent") is None


class TestResolveClass:
    def test_resolves_existing_class(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_class("src/app.py", "App") == "class:src/app.py:App"

    def test_returns_none_for_missing_class(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_class("src/app.py", "Nonexistent") is None


class TestResolveFindingByRuleId:
    def test_resolves_finding_by_rule_id(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_finding_by_rule_id("SAST-001") == "FIND-001"

    def test_returns_none_when_rule_id_not_in_graph(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_finding_by_rule_id("NO-SUCH-RULE") is None


# ── resolve_all_by_type ───────────────────────────────────────────────────────

class TestResolveAllByType:
    def test_returns_all_file_nodes(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        file_nodes = resolver.resolve_all_by_type(NodeType.FILE)
        assert "file:src/app.py" in file_nodes

    def test_returns_all_vulnerability_nodes(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        vuln_nodes = resolver.resolve_all_by_type(NodeType.VULNERABILITY)
        assert "FIND-001" in vuln_nodes

    def test_returns_empty_list_for_absent_type(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:x.py", NodeType.FILE)
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_all_by_type(NodeType.DATABASE) == []

    def test_empty_graph_returns_empty(self) -> None:
        kg = KnowledgeGraph()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_all_by_type(NodeType.FILE) == []


# ── resolve_all_by_source ──────────────────────────────────────────────────────

class TestResolveAllBySource:
    def test_returns_ast_nodes(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        ast_nodes = resolver.resolve_all_by_source("ast")
        assert "file:src/app.py" in ast_nodes
        assert "func:src/app.py:run" in ast_nodes

    def test_returns_scanner_nodes(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        scanner_nodes = resolver.resolve_all_by_source("scanner")
        assert "FIND-001" in scanner_nodes
        assert "FIND-002" in scanner_nodes

    def test_nodes_without_source_not_included(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:no-source.py", NodeType.FILE, {"path": "no-source.py"})
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_all_by_source("ast") == []

    def test_unknown_source_returns_empty(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_all_by_source("nonexistent-source") == []


# ── node_data ─────────────────────────────────────────────────────────────────

class TestNodeData:
    def test_returns_data_for_known_exact_id(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        data = resolver.node_data("FIND-001")
        assert data is not None
        assert data["rule_id"] == "SAST-001"

    def test_returns_data_resolved_by_rule_id(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        data = resolver.node_data("SAST-001")
        assert data is not None
        assert data["title"] == "SQL Injection"

    def test_returns_none_for_unresolvable_id(self) -> None:
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        assert resolver.node_data("NO-SUCH-NODE") is None

    def test_returned_dict_is_a_copy(self) -> None:
        """node_data() must return a copy; mutating it must not affect the graph."""
        kg = _make_kg_with_nodes()
        resolver = GraphIdResolver(kg)
        data = resolver.node_data("FIND-001")
        data["rule_id"] = "MUTATED"
        # Original should be unchanged
        assert kg.graph.nodes["FIND-001"]["rule_id"] == "SAST-001"
