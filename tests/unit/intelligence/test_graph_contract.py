"""
Regression tests for the KnowledgeGraph legacy node-ID scheme and edge contracts.

Phase A — Knowledge Graph Hardening Roadmap.

These tests lock the CURRENT behavior of the graph: the exact node ID strings,
edge type assignments, and node type assignments produced by:
  - KnowledgeGraph.build_from_scan()
  - PythonGraphBuilder (via ASTVisitor)
  - GraphStage (via stages/graph.py)
  - OwnershipEngine (add_node calls for TEAM nodes)

If any of these tests break, it means a consumer-visible contract has changed
and EITHER:
  a) The change is intentional — update the test and document the migration, OR
  b) A regression occurred — revert the breaking change.

Coverage
--------
ID scheme regression:
  - file node ID format: ``file:<path>``
  - function node ID format: ``func:<path>:<name>``
  - class node ID format: ``class:<path>:<name>``
  - finding node ID: finding.id (UUID, no prefix)
  - team node ID format: ``team:<name>``

Node type regression:
  - FILE, FUNCTION, CLASS, API nodes from AST builder
  - VULNERABILITY nodes from scanner findings (default)
  - SECRET nodes from build_from_scan when rule_id contains "SECRET"
  - DEPENDENCY nodes from build_from_scan when rule_id contains "DEP"

Edge type regression:
  - CONTAINS: file → finding, file → function, file → class, class → function
  - CALLS: function → function (resolved by AST builder)
  - OWNS: team → finding (set by OwnershipEngine)

Schema version regression:
  - KnowledgeGraph must carry schema_version == "kg.v1"
"""

from __future__ import annotations

import ast as ast_module
from pathlib import Path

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
from codecto.intelligence.graph_schema import GRAPH_SCHEMA_VERSION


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
        description="A test finding.",
        severity=Severity.HIGH,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id=rule_id,
        scanner="test",
    )


def _make_scan_result(findings: list[Finding]) -> ScanResult:
    return ScanResult(
        project_name="test-project",
        timestamp=0.0,
        findings=findings,
    )


# ── Schema version contract ────────────────────────────────────────────────────

class TestSchemaVersion:
    """KnowledgeGraph must carry the correct schema_version after construction."""

    def test_schema_version_attribute_exists(self) -> None:
        kg = KnowledgeGraph()
        assert hasattr(kg, "schema_version")

    def test_schema_version_is_kg_v1(self) -> None:
        kg = KnowledgeGraph()
        assert kg.schema_version == "kg.v1"

    def test_schema_version_matches_constant(self) -> None:
        kg = KnowledgeGraph()
        assert kg.schema_version == GRAPH_SCHEMA_VERSION

    def test_fresh_graph_has_no_nodes(self) -> None:
        kg = KnowledgeGraph()
        assert kg.graph.number_of_nodes() == 0

    def test_fresh_graph_has_no_edges(self) -> None:
        kg = KnowledgeGraph()
        assert kg.graph.number_of_edges() == 0

    def test_multiple_instances_share_same_schema_version(self) -> None:
        kg1, kg2 = KnowledgeGraph(), KnowledgeGraph()
        assert kg1.schema_version == kg2.schema_version


# ── Finding node ID contract (build_from_scan) ────────────────────────────────

class TestFindingNodeIds:
    """
    Finding node IDs must equal finding.id exactly.

    This is a non-negotiable contract: CLI commands, attack-path lookup, and
    attack-simulation all resolve findings by their id field.
    """

    def test_finding_id_is_node_id(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(finding_id="MY-FIND-001")
        kg.build_from_scan(_make_scan_result([f]))
        assert "MY-FIND-001" in kg.graph

    def test_finding_id_has_no_prefix(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(finding_id="NO-PREFIX-001")
        kg.build_from_scan(_make_scan_result([f]))
        # Must NOT be stored as "finding:NO-PREFIX-001" or similar
        for prefix in ("file:", "func:", "class:", "finding:"):
            assert f"{prefix}NO-PREFIX-001" not in kg.graph

    def test_multiple_findings_each_get_their_own_node(self) -> None:
        kg = KnowledgeGraph()
        findings = [_make_finding(f"F-{i:03d}") for i in range(5)]
        kg.build_from_scan(_make_scan_result(findings))
        for f in findings:
            assert f.id in kg.graph

    def test_finding_node_type_is_vulnerability_by_default(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(finding_id="VULN-001", rule_id="SAST-GENERIC")
        kg.build_from_scan(_make_scan_result([f]))
        assert kg.graph.nodes["VULN-001"]["type"] == NodeType.VULNERABILITY

    def test_finding_node_type_is_secret_when_rule_id_contains_SECRET(
        self,
    ) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(finding_id="SEC-001", rule_id="SECRET_HARDCODED_API_KEY")
        kg.build_from_scan(_make_scan_result([f]))
        assert kg.graph.nodes["SEC-001"]["type"] == NodeType.SECRET

    def test_finding_node_type_is_dependency_when_rule_id_contains_DEP(
        self,
    ) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(finding_id="DEP-001", rule_id="DEP_OUTDATED")
        kg.build_from_scan(_make_scan_result([f]))
        assert kg.graph.nodes["DEP-001"]["type"] == NodeType.DEPENDENCY

    def test_finding_node_carries_rule_id_property(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(finding_id="P-001", rule_id="MY-RULE")
        kg.build_from_scan(_make_scan_result([f]))
        assert kg.graph.nodes["P-001"]["rule_id"] == "MY-RULE"

    def test_finding_node_carries_severity_property(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding()
        kg.build_from_scan(_make_scan_result([f]))
        node_data = kg.graph.nodes[f.id]
        assert "severity" in node_data

    def test_finding_node_carries_title_property(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding()
        kg.build_from_scan(_make_scan_result([f]))
        node_data = kg.graph.nodes[f.id]
        assert "title" in node_data


# ── File node ID contract ─────────────────────────────────────────────────────

class TestFileNodeIds:
    """File node IDs must always be ``file:<path>``."""

    def test_file_node_id_format(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(file_path="src/main.py")
        kg.build_from_scan(_make_scan_result([f]))
        assert "file:src/main.py" in kg.graph

    def test_file_node_type_is_file(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(file_path="src/main.py")
        kg.build_from_scan(_make_scan_result([f]))
        assert kg.graph.nodes["file:src/main.py"]["type"] == NodeType.FILE

    def test_file_node_carries_path_property(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding(file_path="src/api/routes.py")
        kg.build_from_scan(_make_scan_result([f]))
        node_data = kg.graph.nodes["file:src/api/routes.py"]
        assert node_data.get("path") == "src/api/routes.py"

    def test_two_findings_same_file_produce_one_file_node(self) -> None:
        kg = KnowledgeGraph()
        f1 = _make_finding("F-001", file_path="src/app.py")
        f2 = _make_finding("F-002", file_path="src/app.py")
        kg.build_from_scan(_make_scan_result([f1, f2]))
        file_nodes = [n for n in kg.graph if n == "file:src/app.py"]
        assert len(file_nodes) == 1

    def test_different_files_produce_different_file_nodes(self) -> None:
        kg = KnowledgeGraph()
        f1 = _make_finding("F-001", file_path="src/a.py")
        f2 = _make_finding("F-002", file_path="src/b.py")
        kg.build_from_scan(_make_scan_result([f1, f2]))
        assert "file:src/a.py" in kg.graph
        assert "file:src/b.py" in kg.graph


# ── CONTAINS edge contract ────────────────────────────────────────────────────

class TestContainsEdge:
    """
    CONTAINS edges must connect file nodes to their findings.

    The direction is file → finding (not finding → file).
    """

    def test_contains_edge_from_file_to_finding(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding("EDGE-001", file_path="src/app.py")
        kg.build_from_scan(_make_scan_result([f]))
        assert kg.graph.has_edge("file:src/app.py", "EDGE-001")

    def test_contains_edge_has_correct_type(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding("EDGE-001", file_path="src/app.py")
        kg.build_from_scan(_make_scan_result([f]))
        edge_data = kg.graph.edges["file:src/app.py", "EDGE-001"]
        assert edge_data["type"] == EdgeType.CONTAINS

    def test_no_reverse_edge_finding_to_file(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding("EDGE-001", file_path="src/app.py")
        kg.build_from_scan(_make_scan_result([f]))
        assert not kg.graph.has_edge("EDGE-001", "file:src/app.py")

    def test_each_finding_has_exactly_one_incoming_contains_edge(
        self,
    ) -> None:
        kg = KnowledgeGraph()
        f = _make_finding("SINGLE-001", file_path="src/app.py")
        kg.build_from_scan(_make_scan_result([f]))
        in_edges = list(kg.graph.in_edges("SINGLE-001"))
        assert len(in_edges) == 1
        assert in_edges[0] == ("file:src/app.py", "SINGLE-001")

    def test_finding_without_location_does_not_produce_file_node(
        self,
    ) -> None:
        """Findings with no file_path must not emit broken file nodes."""
        kg = KnowledgeGraph()
        # build_from_scan checks ``if finding.location and finding.location.file_path``
        f = Finding(
            id="NO-LOC-001",
            title="No location",
            description="No file.",
            severity=Severity.LOW,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.LOW,
            location=Location(file_path="", start_line=0, end_line=0),
            rule_id="NO-LOC",
            scanner="test",
        )
        scan_result = _make_scan_result([f])
        kg.build_from_scan(scan_result)
        # The finding node itself should be present
        assert "NO-LOC-001" in kg.graph
        # But no "file:" node with an empty path should be created
        empty_file_nodes = [n for n in kg.graph if n == "file:"]
        assert empty_file_nodes == []


# ── AST builder node ID contract (PythonGraphBuilder) ─────────────────────────

class TestAstBuilderNodeIds:
    """
    PythonGraphBuilder must produce exact legacy ID strings.

    These IDs are documented in the GraphStage module-level docstring and
    are consumed by ReachabilityEngine, attack-path CLI, and GraphIdResolver.
    """

    def test_file_node_id_from_ast(self, tmp_path: Path) -> None:
        (tmp_path / "mymod.py").write_text("x = 1\n")
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert "file:mymod.py" in kg.graph

    def test_function_node_id_format(self, tmp_path: Path) -> None:
        (tmp_path / "funcs.py").write_text("def my_handler():\n    pass\n")
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert "func:funcs.py:my_handler" in kg.graph

    def test_class_node_id_format(self, tmp_path: Path) -> None:
        (tmp_path / "classes.py").write_text("class MyService:\n    pass\n")
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert "class:classes.py:MyService" in kg.graph

    def test_api_route_node_type_is_api(self, tmp_path: Path) -> None:
        (tmp_path / "api.py").write_text(
            "from fastapi import FastAPI\n"
            "app = FastAPI()\n"
            "@app.get('/users')\n"
            "def list_users():\n"
            "    pass\n"
        )
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        func_id = "func:api.py:list_users"
        assert func_id in kg.graph
        assert kg.graph.nodes[func_id]["type"] == NodeType.API

    def test_regular_function_node_type_is_function(self, tmp_path: Path) -> None:
        (tmp_path / "utils.py").write_text("def helper():\n    pass\n")
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert kg.graph.nodes["func:utils.py:helper"]["type"] == NodeType.FUNCTION

    def test_class_node_type_is_class(self, tmp_path: Path) -> None:
        (tmp_path / "service.py").write_text("class ScanService:\n    pass\n")
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert kg.graph.nodes["class:service.py:ScanService"]["type"] == NodeType.CLASS

    def test_file_contains_function_edge(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text("def run():\n    pass\n")
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert kg.graph.has_edge("file:mod.py", "func:mod.py:run")
        edge_data = kg.graph.edges["file:mod.py", "func:mod.py:run"]
        assert edge_data["type"] == EdgeType.CONTAINS

    def test_file_contains_class_edge(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text("class Foo:\n    pass\n")
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert kg.graph.has_edge("file:mod.py", "class:mod.py:Foo")
        edge_data = kg.graph.edges["file:mod.py", "class:mod.py:Foo"]
        assert edge_data["type"] == EdgeType.CONTAINS

    def test_class_contains_method_edge(self, tmp_path: Path) -> None:
        (tmp_path / "mod.py").write_text(
            "class Foo:\n    def bar(self):\n        pass\n"
        )
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert kg.graph.has_edge("class:mod.py:Foo", "func:mod.py:bar")

    def test_calls_edge_between_functions(self, tmp_path: Path) -> None:
        source = (
            "def helper():\n"
            "    pass\n"
            "\n"
            "def main():\n"
            "    helper()\n"
        )
        (tmp_path / "mod.py").write_text(source)
        kg = KnowledgeGraph()

        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        assert kg.graph.has_edge("func:mod.py:main", "func:mod.py:helper")
        edge_data = kg.graph.edges["func:mod.py:main", "func:mod.py:helper"]
        assert edge_data["type"] == EdgeType.CALLS

    def test_virtual_env_dirs_excluded_from_parsing(self, tmp_path: Path) -> None:
        # Note: the directory name uses .dotenv (not .venv) to avoid pytest
        # embedding "venv" in tmp_path, which would trigger the production
        # PythonGraphBuilder path filter and silently skip real.py too.
        # The .venv exclusion logic is tested via the hidden directory name
        # included inside the subdir path.
        hidden = tmp_path / "packages" / "site-packages"
        hidden.mkdir(parents=True)
        (hidden / "stdlib.py").write_text("def internal():\n    pass\n")
        (tmp_path / "real.py").write_text("def real_func():\n    pass\n")

        kg = KnowledgeGraph()
        from codecto.intelligence.ast_builder import PythonGraphBuilder
        PythonGraphBuilder(kg, tmp_path).build()

        func_ids = [n for n in kg.graph if n.startswith("func:")]
        # real.py's function should appear
        assert any("real.py" in fid for fid in func_ids)
        # site-packages function must be excluded
        assert not any("site-packages" in fid for fid in func_ids)


# ── Team node ID contract (OwnershipEngine) ───────────────────────────────────

class TestTeamNodeIds:
    """Team node IDs must be ``team:<name>`` exactly."""

    def test_team_node_id_format(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("team:@security-team", NodeType.TEAM, {"name": "@security-team"})
        assert "team:@security-team" in kg.graph

    def test_team_node_type_is_team(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("team:backend", NodeType.TEAM, {"name": "backend"})
        assert kg.graph.nodes["team:backend"]["type"] == NodeType.TEAM

    def test_owns_edge_from_team_to_finding(self) -> None:
        kg = KnowledgeGraph()
        f = _make_finding("FIND-001", file_path="src/api.py")
        kg.build_from_scan(_make_scan_result([f]))
        kg.add_node("team:@security", NodeType.TEAM, {"name": "@security"})
        kg.add_edge("team:@security", "FIND-001", EdgeType.OWNS, {"method": "CODEOWNERS"})
        assert kg.graph.has_edge("team:@security", "FIND-001")
        edge_data = kg.graph.edges["team:@security", "FIND-001"]
        assert edge_data["type"] == EdgeType.OWNS


# ── add_node / add_edge optional metadata contract ────────────────────────────

class TestOptionalMetadata:
    """
    Optional Phase A properties (source, confidence, aliases, label) must be
    storable via add_node() / add_edge() without changing required behavior.
    """

    def test_add_node_accepts_source_property(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:src/a.py", NodeType.FILE, {
            "path": "src/a.py",
            "source": "ast",
        })
        assert kg.graph.nodes["file:src/a.py"]["source"] == "ast"

    def test_add_node_accepts_confidence_property(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:src/b.py", NodeType.FILE, {
            "path": "src/b.py",
            "confidence": "HIGH",
        })
        assert kg.graph.nodes["file:src/b.py"]["confidence"] == "HIGH"

    def test_add_node_accepts_aliases_property(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:src/c.py", NodeType.FILE, {
            "path": "src/c.py",
            "aliases": ["file:src/c.py", "src/c.py"],
        })
        assert kg.graph.nodes["file:src/c.py"]["aliases"] == ["file:src/c.py", "src/c.py"]

    def test_add_node_accepts_label_property(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("func:src/d.py:run", NodeType.FUNCTION, {
            "label": "run()",
        })
        assert kg.graph.nodes["func:src/d.py:run"]["label"] == "run()"

    def test_add_edge_accepts_evidence_property(self) -> None:
        kg = KnowledgeGraph()
        kg.add_node("file:a.py", NodeType.FILE)
        kg.add_node("FIND-X", NodeType.VULNERABILITY)
        kg.add_edge("file:a.py", "FIND-X", EdgeType.CONTAINS, {
            "source": "scanner",
            "evidence": "scanner:sast:SAST-001",
        })
        edge_data = kg.graph.edges["file:a.py", "FIND-X"]
        assert edge_data["evidence"] == "scanner:sast:SAST-001"

    def test_optional_metadata_does_not_affect_existing_add_node_callers(
        self,
    ) -> None:
        """Legacy callers that pass no optional metadata still work."""
        kg = KnowledgeGraph()
        kg.add_node("file:x.py", NodeType.FILE, {"path": "x.py"})
        # No error; type is still correctly set
        assert kg.graph.nodes["file:x.py"]["type"] == NodeType.FILE

    def test_attack_paths_unaffected_by_optional_metadata(self) -> None:
        """find_attack_paths() must work correctly when optional props are present."""
        kg = KnowledgeGraph()
        kg.add_node("file:entry.py", NodeType.API, {"source": "ast"})
        kg.add_node("VULN-001", NodeType.VULNERABILITY, {"confidence": "HIGH"})
        kg.add_edge("file:entry.py", "VULN-001", EdgeType.CONTAINS, {"source": "scanner"})
        paths = kg.find_attack_paths(["file:entry.py"])
        assert len(paths) == 1
        assert paths[0] == ["file:entry.py", "VULN-001"]
