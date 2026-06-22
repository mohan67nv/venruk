"""
Phase D1 — EnrichmentStage tests.

Coverage plan
─────────────
1.  Contract: stage name, run() signature              —  4 tests
2.  No findings — no-op                                —  3 tests
3.  context.findings enriched with owner               —  5 tests
4.  context.ownership_build_result populated           —  5 tests
5.  Graph nodes created via OwnershipGraphBuilder      —  6 tests
6.  Graceful degradation — no graph                    —  5 tests
7.  EnrichmentStage before RiskStage in pipeline       —  4 tests
8.  D1.0 ownership precedence still honoured           —  6 tests
9.  Non-mutation of other context fields               —  4 tests
10. Error resilience                                   —  3 tests
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.ownership_graph import OwnershipBuildResult
from codecto.pipeline.context import PipelineContext
from codecto.plugins.registry import PluginRegistry
from codecto.stages.enrichment import EnrichmentStage


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_finding(
    fid: str = "F-001",
    file_path: str = "src/app.py",
    line: int = 10,
) -> Finding:
    return Finding(
        id=fid,
        title=f"Finding {fid}",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id="SEC-001",
        scanner="test",
    )


def _make_context(
    findings: list[Finding] | None = None,
    graph: KnowledgeGraph | None = None,
    tmp_path: Path | None = None,
) -> PipelineContext:
    ctx = PipelineContext(
        root_path=tmp_path or Path("/tmp/test_enrichment"),
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )
    ctx.findings = findings or []
    ctx.graph = graph
    return ctx


def _stub_engine(owner: str = "@team", method: str = "CODEOWNERS"):
    """Return a mock OwnershipEngine that always resolves to (owner, method)."""
    engine = MagicMock()
    def _enrich(findings, graph=None):
        for f in findings:
            f.owner = owner
            f.metadata["ownership_resolution_method"] = method
    engine.enrich_findings.side_effect = _enrich
    return engine


# ══════════════════════════════════════════════════════════════════════════════
# 1. Contract: stage name, run() signature
# ══════════════════════════════════════════════════════════════════════════════

class TestEnrichmentStageContract:
    def test_stage_has_name_attribute(self):
        assert EnrichmentStage.name == "enrichment"

    def test_stage_name_on_instance(self):
        assert EnrichmentStage().name == "enrichment"

    def test_run_returns_context(self, tmp_path):
        ctx = _make_context(tmp_path=tmp_path)
        result = EnrichmentStage().run(ctx)
        assert result is ctx

    def test_run_accepts_pipeline_context(self, tmp_path):
        ctx = _make_context(tmp_path=tmp_path)
        EnrichmentStage().run(ctx)  # must not raise TypeError


# ══════════════════════════════════════════════════════════════════════════════
# 2. No findings — no-op
# ══════════════════════════════════════════════════════════════════════════════

class TestNoFindings:
    def test_empty_findings_returns_context(self, tmp_path):
        ctx = _make_context(findings=[], tmp_path=tmp_path)
        result = EnrichmentStage().run(ctx)
        assert result is ctx

    def test_empty_findings_ownership_build_result_is_none(self, tmp_path):
        ctx = _make_context(findings=[], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert ctx.ownership_build_result is None

    def test_empty_findings_no_errors(self, tmp_path):
        ctx = _make_context(findings=[], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert ctx.errors == []


# ══════════════════════════════════════════════════════════════════════════════
# 3. context.findings enriched with owner
# ══════════════════════════════════════════════════════════════════════════════

class TestFindingEnrichment:
    def test_finding_owner_set(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @backend\n")
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert finding.owner == "@backend"

    def test_finding_resolution_method_set(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @backend\n")
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert finding.metadata.get("ownership_resolution_method") == "CODEOWNERS"

    def test_multiple_findings_all_enriched(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @team\n")
        findings = [_make_finding(f"F-{i}") for i in range(3)]
        ctx = _make_context(findings=findings, tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert all(f.owner == "@team" for f in findings)

    def test_fallback_when_no_codeowners(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert finding.owner == "Unknown"
        assert finding.metadata.get("ownership_resolution_method") == "Fallback"

    def test_enrichment_uses_root_path_from_context(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @specific-team\n")
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert finding.owner == "@specific-team"


# ══════════════════════════════════════════════════════════════════════════════
# 4. context.ownership_build_result populated
# ══════════════════════════════════════════════════════════════════════════════

class TestOwnershipBuildResultPopulated:
    def test_ownership_build_result_not_none_with_graph(self, tmp_path):
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.ownership_build_result is not None

    def test_ownership_build_result_is_correct_type(self, tmp_path):
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert isinstance(ctx.ownership_build_result, OwnershipBuildResult)

    def test_ownership_build_result_none_without_graph(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], graph=None, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.ownership_build_result is None

    def test_build_result_findings_processed(self, tmp_path):
        findings = [_make_finding(f"F-{i}") for i in range(3)]
        graph = KnowledgeGraph()
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=findings, graph=graph, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.ownership_build_result.findings_processed == 3

    def test_build_result_has_owns_edges(self, tmp_path):
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.ownership_build_result.owns_edge_count == 1


# ══════════════════════════════════════════════════════════════════════════════
# 5. Graph nodes created via OwnershipGraphBuilder
# ══════════════════════════════════════════════════════════════════════════════

class TestGraphNodesCreated:
    def _run(self, tmp_path, owner="Unknown", method="Fallback"):
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        with patch.object(
            __import__("codecto.intelligence.ownership", fromlist=["OwnershipEngine"]).OwnershipEngine,
            "enrich_findings",
            side_effect=lambda findings, graph=None: [
                (setattr(f, "owner", owner) or
                 f.metadata.update({"ownership_resolution_method": method}))
                for f in findings
            ],
        ):
            EnrichmentStage().run(ctx)
        return graph, finding

    def test_team_node_created_for_codeowners(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @backend\n")
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        # CODEOWNERS match → TEAM node
        if finding.owner and finding.owner != "Unknown":
            assert any(n.startswith("team:") for n in graph.graph.nodes())

    def test_owns_edge_in_graph_after_enrichment(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @sec\n")
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        team_id = GraphIdResolver.format_team_id("@sec")
        assert graph.graph.has_edge(team_id, finding.id)

    def test_responsible_for_edge_in_graph(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @sec\n")
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        team_id = GraphIdResolver.format_team_id("@sec")
        file_id = GraphIdResolver.format_file_id("src/app.py")
        assert graph.graph.has_edge(team_id, file_id)

    def test_graph_has_edge_type_owns(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @t\n")
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        team_id = GraphIdResolver.format_team_id("@t")
        edata = graph.graph.edges.get((team_id, finding.id), {})
        assert edata.get("type") == EdgeType.OWNS

    def test_graph_has_edge_type_responsible_for(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @t\n")
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        team_id = GraphIdResolver.format_team_id("@t")
        file_id = GraphIdResolver.format_file_id("src/app.py")
        edata = graph.graph.edges.get((team_id, file_id), {})
        assert edata.get("type") == EdgeType.RESPONSIBLE_FOR

    def test_unknown_owner_gets_team_unknown_node(self, tmp_path):
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert "team:Unknown" in graph.graph


# ══════════════════════════════════════════════════════════════════════════════
# 6. Graceful degradation — no graph
# ══════════════════════════════════════════════════════════════════════════════

class TestGracefulDegradation:
    def test_no_graph_does_not_raise(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], graph=None, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)  # must not raise

    def test_no_graph_still_enriches_findings(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @team\n")
        finding = _make_finding()
        ctx = _make_context(findings=[finding], graph=None, tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert finding.owner == "@team"

    def test_no_graph_ownership_build_result_none(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], graph=None, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.ownership_build_result is None

    def test_no_graph_no_errors_appended(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], graph=None, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.errors == []

    def test_exception_appended_to_context_errors(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        with patch(
            "codecto.intelligence.ownership.OwnershipEngine",
            side_effect=RuntimeError("boom"),
        ):
            EnrichmentStage().run(ctx)
        assert any("boom" in e for e in ctx.errors)


# ══════════════════════════════════════════════════════════════════════════════
# 7. EnrichmentStage before RiskStage in pipeline order
# ══════════════════════════════════════════════════════════════════════════════

class TestPipelineOrder:
    def test_enrichment_stage_exported_from_stages(self):
        from codecto.stages import EnrichmentStage as ES
        assert ES is EnrichmentStage

    def test_enrichment_stage_in_stages_all(self):
        import codecto.stages as stages
        assert "EnrichmentStage" in stages.__all__

    def test_pipeline_context_has_ownership_build_result_field(self, tmp_path):
        ctx = _make_context(tmp_path=tmp_path)
        assert hasattr(ctx, "ownership_build_result")
        assert ctx.ownership_build_result is None

    def test_enrichment_stage_runs_before_risk_in_scan_service(self):
        import inspect
        import codecto.app.scan_service as svc_module
        source = inspect.getsource(svc_module)
        enrichment_idx = source.find("EnrichmentStage()")
        risk_idx = source.find("RiskStage()")
        assert enrichment_idx != -1, "EnrichmentStage() not found in scan_service"
        assert risk_idx != -1, "RiskStage() not found in scan_service"
        assert enrichment_idx < risk_idx, "EnrichmentStage must appear before RiskStage"


# ══════════════════════════════════════════════════════════════════════════════
# 8. D1.0 ownership precedence still honoured
# ══════════════════════════════════════════════════════════════════════════════

class TestD10PrecedencePreserved:
    def test_codeowners_wins_over_fallback(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @codeowner\n")
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert finding.owner == "@codeowner"

    def test_fallback_used_when_no_sources(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert finding.owner == "Unknown"
        assert finding.metadata.get("ownership_resolution_method") == "Fallback"

    def test_git_history_fills_when_no_codeowners(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value="Alice"):
            EnrichmentStage().run(ctx)
        assert finding.owner == "Alice"
        assert finding.metadata.get("ownership_resolution_method") == "Git History"

    def test_service_metadata_used_when_no_codeowners(self, tmp_path):
        svc_dir = tmp_path / "src"
        svc_dir.mkdir()
        (svc_dir / "catalog-info.yaml").write_text("spec:\n  owner: svc-team\n")
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert finding.owner == "svc-team"
        assert finding.metadata.get("ownership_resolution_method") == "Service Metadata"

    def test_method_string_codeowners_unchanged(self, tmp_path):
        (tmp_path / "CODEOWNERS").write_text("*.py @t\n")
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        EnrichmentStage().run(ctx)
        assert finding.metadata["ownership_resolution_method"] == "CODEOWNERS"

    def test_no_team_metadata_implementation(self, tmp_path):
        """Team Metadata remains a placeholder; precedence is unchanged."""
        from codecto.intelligence.ownership import OwnershipEngine
        engine = OwnershipEngine(str(tmp_path))
        assert not hasattr(engine, "_match_team_metadata")


# ══════════════════════════════════════════════════════════════════════════════
# 9. Non-mutation of other context fields
# ══════════════════════════════════════════════════════════════════════════════

class TestNonMutation:
    def test_graph_nodes_before_preserved(self, tmp_path):
        finding = _make_finding()
        graph = KnowledgeGraph()
        graph.add_node("pre-existing", NodeType.FILE, {"path": "existing.py"})
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        ctx = _make_context(findings=[finding], graph=graph, tmp_path=tmp_path)
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert "pre-existing" in graph.graph

    def test_reachability_report_not_touched(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        ctx.reachability_report = "sentinel"
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.reachability_report == "sentinel"

    def test_attack_paths_not_touched(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        ctx.attack_paths = ["sentinel"]
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.attack_paths == ["sentinel"]

    def test_call_site_report_not_touched(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        ctx.call_site_report = "sentinel"
        with patch("codecto.intelligence.ownership.OwnershipEngine._get_git_history_owner", return_value=None), \
             patch("codecto.intelligence.ownership.OwnershipEngine._get_git_blame_owner", return_value=None):
            EnrichmentStage().run(ctx)
        assert ctx.call_site_report == "sentinel"


# ══════════════════════════════════════════════════════════════════════════════
# 10. Error resilience
# ══════════════════════════════════════════════════════════════════════════════

class TestErrorResilience:
    def test_exception_does_not_propagate(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        with patch(
            "codecto.intelligence.ownership.OwnershipEngine",
            side_effect=Exception("fatal"),
        ):
            result = EnrichmentStage().run(ctx)
        assert result is ctx

    def test_exception_appended_to_errors(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        with patch(
            "codecto.intelligence.ownership.OwnershipEngine",
            side_effect=Exception("fatal"),
        ):
            EnrichmentStage().run(ctx)
        assert len(ctx.errors) == 1
        assert "fatal" in ctx.errors[0]

    def test_exception_context_otherwise_intact(self, tmp_path):
        finding = _make_finding()
        ctx = _make_context(findings=[finding], tmp_path=tmp_path)
        ctx.reachability_report = "intact"
        with patch(
            "codecto.intelligence.ownership.OwnershipEngine",
            side_effect=Exception("fatal"),
        ):
            EnrichmentStage().run(ctx)
        assert ctx.reachability_report == "intact"
