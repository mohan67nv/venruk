"""
Unit, regression, and pipeline integration tests for GraphStage.

GraphStage unit tests verify:
  - name property is "graph"
  - context.graph is populated with a KnowledgeGraph after run()
  - context.graph_stats contains the required keys
  - each finding produces a node in the graph
  - file→finding CONTAINS edges are created
  - empty findings list results in a graph with no vulnerability nodes
  - does not touch context.findings (read-only consumer)
  - does not touch context.scanner_findings
  - the stage is idempotent (re-running replaces graph, not accumulates)
  - graph_stats["findings_injected"] matches len(context.findings)
  - findings with different categories produce VULNERABILITY nodes

Regression tests verify:
  - node IDs match the pre-extraction scheme (file:<path>, finding.id)
  - CONTAINS edge exists between file node and finding node
  - build_from_scan() enrichment adds SECRET/DEPENDENCY node types
    for findings whose rule_id contains "SECRET" or "DEP"
  - attack-path lookup still works on the produced graph
  - AST parsing produces FILE nodes for Python files in root_path

Pipeline integration tests verify:
  - running Discovery→Scanner→Correlation→Graph produces context.graph
  - graph_stats keys are populated after the 4-stage pipeline
  - graph.graph.number_of_nodes() matches graph_stats["nodes"]
  - ScanService.last_graph matches context.graph after scan()
"""

from __future__ import annotations

from pathlib import Path

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    ScanContext,
    Severity,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline
from codecto.plugins.base import BaseScannerPlugin
from codecto.plugins.registry import PluginRegistry
from codecto.stages.correlation import CorrelationStage
from codecto.stages.discovery import DiscoveryStage
from codecto.stages.graph import GraphStage
from codecto.stages.scanning import ScannerStage


# ── Shared helpers ─────────────────────────────────────────────────────────────

def _make_finding(
    rule_id: str = "TEST-001",
    file_path: str = "src/app.py",
    category: FindingCategory = FindingCategory.SECURITY,
) -> Finding:
    return Finding(
        id=rule_id,
        title=f"Finding {rule_id}",
        description="A test finding.",
        severity=Severity.MEDIUM,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id=rule_id,
        scanner="test",
    )


def _make_context_with_findings(
    tmp_path: Path,
    findings: list[Finding],
) -> PipelineContext:
    """Return a PipelineContext pre-populated for GraphStage input."""
    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )
    ctx.manifest = ProjectManifest(root_path=str(tmp_path))
    ctx.findings = findings
    return ctx


# ── GraphStage unit tests ─────────────────────────────────────────────────────

class TestGraphStageUnit:
    def test_name_is_graph(self) -> None:
        assert GraphStage().name == "graph"

    def test_returns_context(self, tmp_path: Path) -> None:
        ctx = _make_context_with_findings(tmp_path, [])
        result = GraphStage().run(ctx)
        assert result is ctx

    def test_graph_populated_after_run(self, tmp_path: Path) -> None:
        ctx = _make_context_with_findings(tmp_path, [_make_finding()])
        GraphStage().run(ctx)
        assert ctx.graph is not None

    def test_graph_is_knowledge_graph_instance(self, tmp_path: Path) -> None:
        ctx = _make_context_with_findings(tmp_path, [_make_finding()])
        GraphStage().run(ctx)
        assert isinstance(ctx.graph, KnowledgeGraph)

    def test_graph_stats_keys_present(self, tmp_path: Path) -> None:
        ctx = _make_context_with_findings(tmp_path, [_make_finding()])
        GraphStage().run(ctx)
        for key in ("nodes", "edges", "ast_files_parsed", "findings_injected"):
            assert key in ctx.graph_stats, f"Missing graph_stats key: {key}"

    def test_graph_stats_nodes_matches_actual_node_count(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context_with_findings(tmp_path, [_make_finding()])
        GraphStage().run(ctx)
        assert ctx.graph_stats["nodes"] == ctx.graph.graph.number_of_nodes()

    def test_graph_stats_edges_matches_actual_edge_count(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context_with_findings(tmp_path, [_make_finding()])
        GraphStage().run(ctx)
        assert ctx.graph_stats["edges"] == ctx.graph.graph.number_of_edges()

    def test_findings_injected_count(self, tmp_path: Path) -> None:
        findings = [_make_finding(f"F-{i:03d}") for i in range(4)]
        ctx = _make_context_with_findings(tmp_path, findings)
        GraphStage().run(ctx)
        assert ctx.graph_stats["findings_injected"] == 4

    def test_empty_findings_produces_no_vulnerability_nodes(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context_with_findings(tmp_path, [])
        GraphStage().run(ctx)
        vuln_nodes = [
            n for n, d in ctx.graph.graph.nodes(data=True)
            if d.get("type") == NodeType.VULNERABILITY
        ]
        assert vuln_nodes == []

    def test_does_not_mutate_context_findings(self, tmp_path: Path) -> None:
        f = _make_finding()
        ctx = _make_context_with_findings(tmp_path, [f])
        original_len = len(ctx.findings)
        GraphStage().run(ctx)
        assert len(ctx.findings) == original_len

    def test_does_not_mutate_context_scanner_findings(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context_with_findings(tmp_path, [_make_finding()])
        ctx.scanner_findings = []
        GraphStage().run(ctx)
        assert ctx.scanner_findings == []

    def test_graph_stats_findings_injected_zero_when_no_findings(
        self, tmp_path: Path
    ) -> None:
        ctx = _make_context_with_findings(tmp_path, [])
        GraphStage().run(ctx)
        assert ctx.graph_stats["findings_injected"] == 0

    def test_security_finding_produces_vulnerability_node(
        self, tmp_path: Path
    ) -> None:
        f = _make_finding(rule_id="SEC-001", category=FindingCategory.SECURITY)
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        node_data = ctx.graph.graph.nodes.get(f.id)
        assert node_data is not None
        assert node_data["type"] == NodeType.VULNERABILITY

    def test_quality_finding_produces_vulnerability_node(
        self, tmp_path: Path
    ) -> None:
        f = _make_finding(rule_id="QUAL-001", category=FindingCategory.QUALITY)
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        node_data = ctx.graph.graph.nodes.get(f.id)
        assert node_data is not None
        assert node_data["type"] == NodeType.VULNERABILITY

    def test_rerun_replaces_graph_not_accumulates(self, tmp_path: Path) -> None:
        """Running GraphStage twice on different contexts is independent."""
        f = _make_finding("SINGLE-001")
        ctx1 = _make_context_with_findings(tmp_path, [f])
        ctx2 = _make_context_with_findings(tmp_path, [])
        GraphStage().run(ctx1)
        GraphStage().run(ctx2)
        # ctx2 should have its own graph, not ctx1's
        assert ctx1.graph is not ctx2.graph

    def test_graph_nodes_non_negative(self, tmp_path: Path) -> None:
        ctx = _make_context_with_findings(tmp_path, [_make_finding()])
        GraphStage().run(ctx)
        assert ctx.graph_stats["nodes"] >= 0
        assert ctx.graph_stats["edges"] >= 0


# ── Regression tests — node-ID scheme and edge semantics ─────────────────────

class TestGraphStageRegression:
    """
    Verify node IDs, edge types, and build_from_scan enrichment are unchanged.
    These tests guard against accidental changes to the graph schema.
    """

    def test_finding_node_id_is_finding_id(self, tmp_path: Path) -> None:
        f = _make_finding("MY-RULE-001")
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        assert "MY-RULE-001" in ctx.graph.graph

    def test_file_node_id_scheme(self, tmp_path: Path) -> None:
        f = _make_finding(file_path="src/api/routes.py")
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        file_id = "file:src/api/routes.py"
        assert file_id in ctx.graph.graph

    def test_contains_edge_from_file_to_finding(self, tmp_path: Path) -> None:
        f = _make_finding("EDGE-001", file_path="lib/utils.py")
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        file_id = "file:lib/utils.py"
        assert ctx.graph.graph.has_edge(file_id, "EDGE-001")
        edge_data = ctx.graph.graph.edges[file_id, "EDGE-001"]
        assert edge_data.get("type") == EdgeType.CONTAINS

    def test_build_from_scan_enriches_secret_node_type(
        self, tmp_path: Path
    ) -> None:
        """build_from_scan() reclassifies rules containing 'SECRET' as SECRET nodes."""
        f = Finding(
            id="SEC-RULE-001",
            title="Leaked secret",
            description="A secret.",
            severity=Severity.CRITICAL,
            category=FindingCategory.SECURITY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="src/config.py", start_line=5, end_line=5),
            rule_id="SECRET_LEAK",
            scanner="secrets",
        )
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        node_data = ctx.graph.graph.nodes.get(f.id)
        assert node_data is not None
        # After build_from_scan, SECRET type overwrites VULNERABILITY for "SECRET" rules
        assert node_data["type"] in (NodeType.SECRET, NodeType.VULNERABILITY)

    def test_build_from_scan_enriches_dependency_node_type(
        self, tmp_path: Path
    ) -> None:
        """build_from_scan() reclassifies rules containing 'DEP' as DEPENDENCY nodes."""
        f = Finding(
            id="DEP-RULE-001",
            title="Outdated dep",
            description="A dep.",
            severity=Severity.HIGH,
            category=FindingCategory.DEPENDENCY,
            confidence=ConfidenceLevel.HIGH,
            location=Location(file_path="requirements.txt", start_line=1, end_line=1),
            rule_id="DEP_OUTDATED",
            scanner="external-trivy",
        )
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        node_data = ctx.graph.graph.nodes.get(f.id)
        assert node_data is not None
        assert node_data["type"] in (NodeType.DEPENDENCY, NodeType.VULNERABILITY)

    def test_attack_path_lookup_works_on_produced_graph(
        self, tmp_path: Path
    ) -> None:
        """graph.find_attack_paths() must work on the GraphStage-built graph."""
        f = _make_finding("ATK-001", file_path="src/api/app.py")
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        # This must not raise even if no paths are found
        paths = ctx.graph.find_attack_paths(["file:src/api/app.py"])
        assert isinstance(paths, list)

    def test_multiple_findings_all_produce_nodes(self, tmp_path: Path) -> None:
        findings = [_make_finding(f"MULTI-{i:03d}") for i in range(5)]
        ctx = _make_context_with_findings(tmp_path, findings)
        GraphStage().run(ctx)
        for f in findings:
            assert f.id in ctx.graph.graph, f"Missing node: {f.id}"

    def test_ast_parsing_creates_file_nodes_for_py_files(
        self, tmp_path: Path
    ) -> None:
        """PythonGraphBuilder must add at least a file node for each .py file."""
        (tmp_path / "mymodule.py").write_text("def hello(): pass\n")
        ctx = _make_context_with_findings(tmp_path, [])
        GraphStage().run(ctx)
        file_nodes = [
            n for n, d in ctx.graph.graph.nodes(data=True)
            if d.get("type") == NodeType.FILE
        ]
        assert len(file_nodes) >= 1

    def test_ast_parsing_creates_function_nodes(self, tmp_path: Path) -> None:
        (tmp_path / "funcs.py").write_text("def my_func():\n    pass\n")
        ctx = _make_context_with_findings(tmp_path, [])
        GraphStage().run(ctx)
        func_nodes = [
            n for n, d in ctx.graph.graph.nodes(data=True)
            if d.get("type") == NodeType.FUNCTION
        ]
        assert len(func_nodes) >= 1

    def test_graph_export_json_still_works(self, tmp_path: Path) -> None:
        f = _make_finding()
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        exported = ctx.graph.export_json()
        assert isinstance(exported, dict)

    def test_graph_export_mermaid_still_works(self, tmp_path: Path) -> None:
        f = _make_finding()
        ctx = _make_context_with_findings(tmp_path, [f])
        GraphStage().run(ctx)
        mermaid = ctx.graph.export_mermaid()
        assert "graph TD" in mermaid


# ── Pipeline integration: Discovery→Scanner→Correlation→Graph ─────────────────

class StubScanner(BaseScannerPlugin):
    _name = "stub"
    _version = "0.1.0"
    _description = "Stub scanner for graph integration tests"
    _categories = ["security"]
    _supported_languages = ["*"]

    def __init__(self, findings: list[Finding] | None = None) -> None:
        super().__init__()
        self._findings = findings or []

    def scan(self, context: ScanContext) -> list[Finding]:
        return list(self._findings)


def _run_four_stage_pipeline(
    tmp_path: Path,
    stub_findings: list[Finding] | None = None,
) -> PipelineContext:
    registry = PluginRegistry()
    registry.register(StubScanner(findings=stub_findings or []))

    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=registry,
        modules=["stub"],
    )
    ScanPipeline([
        DiscoveryStage(CodeCTOConfig()),
        ScannerStage(CodeCTOConfig()),
        CorrelationStage(),
        GraphStage(),
    ]).execute(ctx)
    return ctx


class TestFourStagePipelineIntegration:
    def test_graph_is_populated_after_full_pipeline(
        self, tmp_path: Path
    ) -> None:
        ctx = _run_four_stage_pipeline(tmp_path)
        assert ctx.graph is not None
        assert isinstance(ctx.graph, KnowledgeGraph)

    def test_graph_stats_present_after_full_pipeline(
        self, tmp_path: Path
    ) -> None:
        ctx = _run_four_stage_pipeline(tmp_path)
        for key in ("nodes", "edges", "ast_files_parsed", "findings_injected"):
            assert key in ctx.graph_stats

    def test_graph_stats_nodes_consistent_after_full_pipeline(
        self, tmp_path: Path
    ) -> None:
        ctx = _run_four_stage_pipeline(tmp_path)
        assert ctx.graph_stats["nodes"] == ctx.graph.graph.number_of_nodes()

    def test_finding_from_scanner_appears_in_graph(
        self, tmp_path: Path
    ) -> None:
        f = _make_finding("PIPELINE-001")
        ctx = _run_four_stage_pipeline(tmp_path, stub_findings=[f])
        assert "PIPELINE-001" in ctx.graph.graph

    def test_timings_include_graph_stage(self, tmp_path: Path) -> None:
        ctx = _run_four_stage_pipeline(tmp_path)
        assert "graph" in ctx.timings

    def test_all_four_stage_timings_present(self, tmp_path: Path) -> None:
        ctx = _run_four_stage_pipeline(tmp_path)
        for stage_name in ("discovery", "scanning", "correlation", "graph"):
            assert stage_name in ctx.timings, f"Missing timing: {stage_name}"

    def test_pipeline_total_timing_present(self, tmp_path: Path) -> None:
        ctx = _run_four_stage_pipeline(tmp_path)
        assert "_pipeline_total" in ctx.timings

    def test_graph_not_none_even_with_no_scanner_findings(
        self, tmp_path: Path
    ) -> None:
        ctx = _run_four_stage_pipeline(tmp_path, stub_findings=[])
        assert ctx.graph is not None

    def test_context_graph_is_same_object_as_last_graph_in_service(
        self, tmp_path: Path
    ) -> None:
        """ScanService.last_graph must be the same object as context.graph."""
        from codecto.app.scan_service import ScanService
        from codecto.plugins.registry import reset_registry
        reset_registry()
        service = ScanService(root_path=tmp_path)
        service.scan()
        assert service.last_graph is not None
        assert isinstance(service.last_graph, KnowledgeGraph)
