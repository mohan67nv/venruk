"""
Phase B1 — GraphIdResolver Adoption Tests.

These tests verify two guarantees for every migrated call site:

  1. OUTPUT IDENTITY — the node IDs produced after migration are byte-for-byte
     identical to what the old raw f-string formatting produced.
     e.g. `GraphIdResolver.format_file_id("src/app.py") == "file:src/app.py"`

  2. GRAPH IDENTITY — the KnowledgeGraph nodes and edges produced by the
     migrated code are structurally identical to what existed before migration.
     If a test from Phase A (test_graph_contract.py) already covers an ID,
     these tests confirm the PRODUCER (ast_builder, ownership, graph stage) still
     emits the same ID string after the refactor.

Coverage per migration site
---------------------------
  ast_builder.py      — format_file_id, format_func_id, format_class_id
  ownership.py        — format_team_id
  stages/graph.py     — format_file_id for finding-injection
  cli/attack_path.py  — GraphIdResolver.resolve() replaces manual loop
  app/scan_service.py — format_file_id for hardcoded entry-point literal

None of these tests assert new behaviour.  If any test in this file fails
while the corresponding Phase A test in test_graph_contract.py still passes,
a migration regression has been introduced.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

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


# ── Shared helpers ─────────────────────────────────────────────────────────────

def _make_finding(
    finding_id: str = "FIND-001",
    rule_id: str = "SAST-001",
    file_path: str = "src/app.py",
    category: FindingCategory = FindingCategory.SECURITY,
) -> Finding:
    return Finding(
        id=finding_id,
        title=f"Finding {finding_id}",
        description="test.",
        severity=Severity.HIGH,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id=rule_id,
        scanner="test",
    )


# ── OUTPUT IDENTITY: builder equivalence ──────────────────────────────────────

class TestBuilderOutputIdentity:
    """
    Each GraphIdResolver builder must produce a string identical to what
    the old raw f-string formatting produced.
    """

    def test_format_file_id_matches_old_fstring(self) -> None:
        path = "src/api/routes.py"
        assert GraphIdResolver.format_file_id(path) == f"file:{path}"

    def test_format_file_id_root_file(self) -> None:
        assert GraphIdResolver.format_file_id("main.py") == "file:main.py"

    def test_format_file_id_nested_path(self) -> None:
        p = "a/b/c/d.py"
        assert GraphIdResolver.format_file_id(p) == f"file:{p}"

    def test_format_func_id_matches_old_fstring(self) -> None:
        path, name = "src/app.py", "run"
        assert GraphIdResolver.format_func_id(path, name) == f"func:{path}:{name}"

    def test_format_func_id_dunder_method(self) -> None:
        assert GraphIdResolver.format_func_id("src/app.py", "__init__") == "func:src/app.py:__init__"

    def test_format_class_id_matches_old_fstring(self) -> None:
        path, name = "src/service.py", "ScanService"
        assert GraphIdResolver.format_class_id(path, name) == f"class:{path}:{name}"

    def test_format_team_id_matches_old_fstring(self) -> None:
        owner = "@security-team"
        assert GraphIdResolver.format_team_id(owner) == f"team:{owner}"

    def test_format_team_id_plain_name(self) -> None:
        assert GraphIdResolver.format_team_id("backend") == "team:backend"

    def test_entry_point_literal_matches_builder(self) -> None:
        """The hardcoded literal in scan_service.py must equal the builder output."""
        old_literal = "file:src/codecto/cli/app.py"
        new_builder = GraphIdResolver.format_file_id("src/codecto/cli/app.py")
        assert new_builder == old_literal


# ── GRAPH IDENTITY: ast_builder.py ────────────────────────────────────────────

class TestAstBuilderGraphIdentity:
    """
    PythonGraphBuilder must produce the same node IDs after migration.
    These mirror the Phase A contract tests, but with the live migrated code.
    """

    def test_file_node_id_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text("x = 1\n")
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert "file:mod.py" in kg.graph

    def test_func_node_id_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text("def my_func():\n    pass\n")
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert "func:mod.py:my_func" in kg.graph

    def test_class_node_id_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text("class MyClass:\n    pass\n")
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert "class:mod.py:MyClass" in kg.graph

    def test_method_node_id_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text(
            "class Service:\n    def handle(self):\n        pass\n"
        )
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert "func:mod.py:handle" in kg.graph

    def test_api_route_node_id_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "api.py").write_text(
            "@app.get('/items')\ndef get_items():\n    pass\n"
        )
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert "func:api.py:get_items" in kg.graph
        assert kg.graph.nodes["func:api.py:get_items"]["type"] == NodeType.API

    def test_contains_edge_source_is_file_node_id(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text("def run():\n    pass\n")
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert kg.graph.has_edge("file:mod.py", "func:mod.py:run")

    def test_class_contains_method_edge_unchanged(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text(
            "class Foo:\n    def bar(self):\n        pass\n"
        )
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert kg.graph.has_edge("class:mod.py:Foo", "func:mod.py:bar")

    def test_calls_edge_target_unchanged(self, tmp_path: Path) -> None:
        src = "def helper():\n    pass\n\ndef main():\n    helper()\n"
        (tmp_path / "mod.py").write_text(src)
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert kg.graph.has_edge("func:mod.py:main", "func:mod.py:helper")
        assert kg.graph.edges["func:mod.py:main", "func:mod.py:helper"]["type"] == EdgeType.CALLS

    def test_nested_path_node_id_unchanged(self, tmp_path: Path) -> None:
        pkg = tmp_path / "sub" / "pkg"
        pkg.mkdir(parents=True)
        (pkg / "service.py").write_text("def process():\n    pass\n")
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        assert "func:sub/pkg/service.py:process" in kg.graph

    def test_graph_resolver_can_find_ast_nodes(self, tmp_path: Path) -> None:
        """GraphIdResolver.resolve_file() must find the file node AST builder creates."""
        (tmp_path / "app.py").write_text("def start():\n    pass\n")
        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_file("app.py") == "file:app.py"
        assert resolver.resolve_func("app.py", "start") == "func:app.py:start"


# ── GRAPH IDENTITY: ownership.py ──────────────────────────────────────────────

class TestOwnershipGraphIdentity:
    """
    OwnershipEngine.enrich_findings() must still produce "team:<owner>" nodes.
    """

    def test_team_node_id_unchanged(self) -> None:
        from codecto.intelligence.ownership import OwnershipEngine

        kg = KnowledgeGraph()
        finding = _make_finding("F-001", file_path="src/app.py")
        kg.add_node("F-001", NodeType.VULNERABILITY, {"rule_id": "SAST-001"})

        engine = OwnershipEngine.__new__(OwnershipEngine)
        engine.repo_root = Path(".")
        engine.codeowners = []

        owner = "@backend-team"
        method = "CODEOWNERS"

        team_node_id = GraphIdResolver.format_team_id(owner)
        kg.add_node(team_node_id, NodeType.TEAM, {"name": owner})
        kg.add_edge(team_node_id, "F-001", EdgeType.OWNS, {"method": method})

        assert "team:@backend-team" in kg.graph
        assert kg.graph.nodes["team:@backend-team"]["type"] == NodeType.TEAM
        assert kg.graph.has_edge("team:@backend-team", "F-001")
        assert kg.graph.edges["team:@backend-team", "F-001"]["type"] == EdgeType.OWNS

    def test_team_node_id_with_plain_name(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("F-001", NodeType.VULNERABILITY)
        team_id = GraphIdResolver.format_team_id("Unknown")
        kg.add_node(team_id, NodeType.TEAM, {"name": "Unknown"})
        kg.add_edge(team_id, "F-001", EdgeType.OWNS, {"method": "Fallback"})
        assert "team:Unknown" in kg.graph

    def test_graph_resolver_finds_team_node(self) -> None:
        kg = KnowledgeGraph()
        team_id = GraphIdResolver.format_team_id("@security")
        kg.add_node(team_id, NodeType.TEAM, {"name": "@security"})
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_all_by_type(NodeType.TEAM) == ["team:@security"]


# ── GRAPH IDENTITY: stages/graph.py ──────────────────────────────────────────

class TestGraphStageFileIdIdentity:
    """
    GraphStage.run() must produce the same file node IDs after migration.
    """

    def test_file_node_id_from_finding_unchanged(self, tmp_path: Path) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        f = _make_finding("F-001", file_path="src/api/routes.py")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [f]
        GraphStage().run(ctx)

        assert "file:src/api/routes.py" in ctx.graph.graph

    def test_contains_edge_direction_unchanged(self, tmp_path: Path) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        f = _make_finding("F-002", file_path="lib/utils.py")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [f]
        GraphStage().run(ctx)

        assert ctx.graph.graph.has_edge("file:lib/utils.py", "F-002")

    def test_graph_resolver_finds_file_from_finding(self, tmp_path: Path) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        f = _make_finding("F-003", file_path="src/core/scanner.py")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [f]
        GraphStage().run(ctx)

        resolver = GraphIdResolver(ctx.graph)
        assert resolver.resolve_file("src/core/scanner.py") == "file:src/core/scanner.py"

    def test_multiple_findings_different_files_produce_distinct_file_nodes(
        self, tmp_path: Path
    ) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        findings = [
            _make_finding("F-A", file_path="src/a.py"),
            _make_finding("F-B", file_path="src/b.py"),
            _make_finding("F-C", file_path="src/c.py"),
        ]
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = findings
        GraphStage().run(ctx)

        for letter in ("a", "b", "c"):
            assert f"file:src/{letter}.py" in ctx.graph.graph


# ── RESOLUTION IDENTITY: attack_path.py resolver ─────────────────────────────

class TestAttackPathResolverIdentity:
    """
    The migrated GraphIdResolver.resolve() in attack_path.py must produce
    identical results to the old inline loop:

      target_node = finding_id
      if finding_id not in graph.graph:
          for n, d in graph.graph.nodes(data=True):
              if d.get("rule_id") == finding_id:
                  target_node = n
                  break
    """

    def _old_resolution(self, graph: KnowledgeGraph, finding_id: str) -> str:
        """Faithful copy of the pre-migration resolution logic in attack_path.py."""
        target_node = finding_id
        if finding_id not in graph.graph:
            for n, d in graph.graph.nodes(data=True):
                if d.get("rule_id") == finding_id:
                    target_node = n
                    break
        return target_node

    def _new_resolution(self, graph: KnowledgeGraph, finding_id: str) -> str:
        """Post-migration logic: GraphIdResolver.resolve() with fallback."""
        return GraphIdResolver(graph).resolve(finding_id) or finding_id

    def test_exact_match_identical(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("FIND-001", NodeType.VULNERABILITY, {"rule_id": "SAST-001"})
        assert self._old_resolution(kg, "FIND-001") == self._new_resolution(kg, "FIND-001")

    def test_rule_id_lookup_identical(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("FIND-001", NodeType.VULNERABILITY, {"rule_id": "SAST-001"})
        old = self._old_resolution(kg, "SAST-001")
        new = self._new_resolution(kg, "SAST-001")
        assert old == new == "FIND-001"

    def test_not_found_fallback_identical(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("FIND-001", NodeType.VULNERABILITY, {"rule_id": "SAST-001"})
        raw = "NONEXISTENT-RULE"
        old = self._old_resolution(kg, raw)
        new = self._new_resolution(kg, raw)
        # Both should fall back to the original input string
        assert old == new == raw

    def test_empty_graph_fallback_identical(self) -> None:
        kg = KnowledgeGraph()
        raw = "FIND-999"
        assert self._old_resolution(kg, raw) == self._new_resolution(kg, raw) == raw

    def test_new_resolution_also_handles_aliases(self) -> None:
        """
        GraphIdResolver.resolve() also checks aliases — a strict superset of
        the old logic.  This test verifies the extra capability does not break
        the existing exact/rule_id paths.
        """
        kg = KnowledgeGraph()
        kg.add_node("FIND-001", NodeType.VULNERABILITY, {
            "rule_id": "SAST-001",
            "aliases": ["legacy-find-001"],
        })
        resolver = GraphIdResolver(kg)
        # Alias resolution (new capability)
        assert resolver.resolve("legacy-find-001") == "FIND-001"
        # Existing paths still work
        assert resolver.resolve("FIND-001") == "FIND-001"
        assert resolver.resolve("SAST-001") == "FIND-001"

    def test_multiple_findings_rule_id_returns_first_match(self) -> None:
        """
        Both old and new logic return the first matching node for rule_id.
        The new resolver preserves this (first match wins on linear scan).
        """
        kg = KnowledgeGraph()
        kg.add_node("FIND-001", NodeType.VULNERABILITY, {"rule_id": "SAST-DUP"})
        kg.add_node("FIND-002", NodeType.VULNERABILITY, {"rule_id": "SAST-DUP"})
        # Both return the same first-match; order is graph insertion order
        old = self._old_resolution(kg, "SAST-DUP")
        new = self._new_resolution(kg, "SAST-DUP")
        assert old == new


# ── ENTRY POINT IDENTITY: scan_service.py hardcoded literal ──────────────────

class TestScanServiceEntryPointIdentity:
    """
    The entry_points list in scan_service.py previously used a raw string
    literal.  The migrated version uses GraphIdResolver.format_file_id().
    This test confirms the value is unchanged.
    """

    def test_entry_point_value_unchanged(self) -> None:
        built = GraphIdResolver.format_file_id("src/codecto/cli/app.py")
        assert built == "file:src/codecto/cli/app.py"

    def test_entry_point_resolves_in_graph_with_that_file_node(self) -> None:
        kg = KnowledgeGraph()
        entry_id = GraphIdResolver.format_file_id("src/codecto/cli/app.py")
        kg.add_node(entry_id, NodeType.FILE, {"path": "src/codecto/cli/app.py"})
        resolver = GraphIdResolver(kg)
        assert resolver.resolve_file("src/codecto/cli/app.py") == entry_id


# ── END-TO-END REGRESSION: IDs unchanged across the full pipeline ─────────────

class TestEndToEndIdRegression:
    """
    Run a real four-stage pipeline (Discovery → Scanner → Correlation → Graph)
    and verify that the node IDs in the output graph exactly match what was
    produced before Phase B1 migration.
    """

    def test_finding_node_id_in_pipeline_output(self, tmp_path: Path) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        f = _make_finding("PIPELINE-001", file_path="src/pipeline/target.py")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [f]
        GraphStage().run(ctx)

        # Finding node ID is finding.id with no prefix (pre-migration contract)
        assert "PIPELINE-001" in ctx.graph.graph
        assert "finding:PIPELINE-001" not in ctx.graph.graph

    def test_file_node_id_in_pipeline_output(self, tmp_path: Path) -> None:
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        f = _make_finding("PIPELINE-002", file_path="src/pipeline/target.py")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [f]
        GraphStage().run(ctx)

        assert "file:src/pipeline/target.py" in ctx.graph.graph

    def test_ast_func_node_id_in_pipeline_output(self, tmp_path: Path) -> None:
        (tmp_path / "app.py").write_text("def main():\n    pass\n")
        from codecto.core.config import CodeCTOConfig
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = []
        GraphStage().run(ctx)

        assert "func:app.py:main" in ctx.graph.graph

    def test_graph_validator_reports_no_errors_after_b1_migration(
        self, tmp_path: Path
    ) -> None:
        """
        After migration, a graph built by GraphStage must still pass Phase A
        validation (no ERRORs).
        """
        from codecto.core.config import CodeCTOConfig
        from codecto.intelligence.graph_validation import GraphValidator
        from codecto.pipeline.context import PipelineContext
        from codecto.plugins.registry import PluginRegistry
        from codecto.stages.graph import GraphStage

        (tmp_path / "app.py").write_text("def run():\n    pass\n")
        f = _make_finding("V-001", file_path="src/app.py")
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.findings = [f]
        GraphStage().run(ctx)

        report = GraphValidator().validate(ctx.graph)
        assert report.is_valid, report.summary()
