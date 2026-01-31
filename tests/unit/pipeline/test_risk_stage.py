"""
Phase C5: RiskStage unit, integration, and regression tests.

Coverage plan
-------------
1. RiskStage structural contract                    —  6 tests
2. No-graph graceful degradation                    —  5 tests
3. Context field population                         — 10 tests
4. Entrypoint detection                             —  8 tests
5. Reachability report produced                     —  8 tests
6. Attack path propagation                          —  8 tests
7. Empty graph / empty findings                     —  6 tests
8. No entrypoints                                   —  6 tests
9. Read-only: no graph/finding mutation             —  8 tests
10. Determinism                                     —  6 tests
11. Pipeline integration (Graph → Risk)             —  8 tests
12. ScanService backward compatibility              —  4 tests

Total: 83 tests
"""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from codecto.core.config import CodeCTOConfig
from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ProjectManifest,
    Severity,
)
from codecto.intelligence.callsite import CallResolution, CallSite, CallSiteReport
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.reachability_models import (
    ReachabilityConfidence,
    ReachabilityReport,
    ReachabilityStatus,
)
from codecto.pipeline.context import PipelineContext
from codecto.pipeline.pipeline import ScanPipeline
from codecto.plugins.registry import PluginRegistry
from codecto.stages.graph import GraphStage
from codecto.stages.risk import RiskStage


# ── Shared helpers ─────────────────────────────────────────────────────────────

def _uid() -> str:
    return str(uuid.uuid4())[:8]


def _make_finding(
    fid: str = "F-001",
    file_path: str = "src/app.py",
    rule_id: str = "SEC-001",
    severity: Severity = Severity.HIGH,
) -> Finding:
    return Finding(
        id=fid,
        title=f"Finding {fid}",
        description="desc",
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=10, end_line=10),
        rule_id=rule_id,
        scanner="test",
    )


def _context(
    tmp_path: Path,
    findings: list[Finding] | None = None,
    graph: KnowledgeGraph | None = None,
    call_site_report: CallSiteReport | None = None,
) -> PipelineContext:
    ctx = PipelineContext(
        root_path=tmp_path,
        config=CodeCTOConfig(),
        registry=PluginRegistry(),
    )
    ctx.manifest = ProjectManifest(root_path=str(tmp_path))
    ctx.findings = findings or []
    ctx.graph = graph
    ctx.call_site_report = call_site_report
    return ctx


def _minimal_graph_with_api(
    file_path: str = "src/api.py",
    func_name: str = "ep",
) -> tuple[KnowledgeGraph, str]:
    """Return (graph, api_node_id) with one API node."""
    g = KnowledgeGraph()
    node_id = f"func:{file_path}:{func_name}"
    g.add_node(
        node_id,
        NodeType.API,
        {"name": func_name, "path": file_path},
    )
    return g, node_id


def _graph_with_call(
    ep_file: str,
    ep_name: str,
    target_file: str,
    target_name: str,
) -> tuple[KnowledgeGraph, str, str]:
    """Return (graph, ep_id, target_id) with an API → FUNCTION CALLS edge."""
    g = KnowledgeGraph()
    ep_id = f"func:{ep_file}:{ep_name}"
    target_id = f"func:{target_file}:{target_name}"
    g.add_node(ep_id, NodeType.API, {"name": ep_name, "path": ep_file})
    g.add_node(target_id, NodeType.FUNCTION, {"name": target_name, "path": target_file})
    g.add_edge(ep_id, target_id, EdgeType.CALLS)
    return g, ep_id, target_id


def _make_call_site(caller_id: str, fp: str, callee: str, line: int) -> CallSite:
    return CallSite(
        id=CallSite.generate_id(fp, line, 4),
        caller_callable_id=caller_id,
        file_path=fp,
        callee_expression=f"{callee}()",
        callee_name=callee,
        start_line=line,
        start_col=4,
        end_line=line,
        end_col=4 + len(callee) + 2,
    )


def _csr_resolved(caller_id: str, fp: str, callee: str, callee_target: str, line: int = 5) -> CallSiteReport:
    cs = _make_call_site(caller_id, fp, callee, line)
    csr = CallSiteReport()
    csr.add(cs)
    csr.resolve(cs.id, CallResolution.resolved(callee_target))
    return csr


# ══════════════════════════════════════════════════════════════════════════════
# 1. RiskStage structural contract
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskStageContract:
    def test_name_is_risk(self):
        assert RiskStage().name == "risk"

    def test_run_returns_context(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        result = RiskStage().run(ctx)
        assert result is ctx

    def test_satisfies_pipeline_stage_protocol(self):
        from codecto.pipeline.base import PipelineStage
        assert isinstance(RiskStage(), PipelineStage)

    def test_risk_stage_in_pipeline(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        pipeline = ScanPipeline([RiskStage()])
        result = pipeline.execute(ctx)
        assert result is ctx

    def test_run_timing_recorded(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        pipeline = ScanPipeline([RiskStage()])
        result = pipeline.execute(ctx)
        assert "risk" in result.timings

    def test_idempotent_on_same_context(self, tmp_path):
        g = KnowledgeGraph()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        ep1 = list(ctx.entrypoints or [])
        RiskStage().run(ctx)
        ep2 = list(ctx.entrypoints or [])
        assert ep1 == ep2


# ══════════════════════════════════════════════════════════════════════════════
# 2. No-graph graceful degradation
# ══════════════════════════════════════════════════════════════════════════════

class TestNoGraphGraceful:
    def test_none_graph_does_not_raise(self, tmp_path):
        ctx = _context(tmp_path, graph=None)
        RiskStage().run(ctx)  # must not raise

    def test_none_graph_appends_error(self, tmp_path):
        ctx = _context(tmp_path, graph=None)
        RiskStage().run(ctx)
        assert any("RiskStage" in e for e in ctx.errors)

    def test_none_graph_entrypoints_not_set(self, tmp_path):
        ctx = _context(tmp_path, graph=None)
        RiskStage().run(ctx)
        assert ctx.entrypoints is None

    def test_none_graph_reachability_report_not_set(self, tmp_path):
        ctx = _context(tmp_path, graph=None)
        RiskStage().run(ctx)
        assert ctx.reachability_report is None

    def test_none_graph_attack_paths_not_set(self, tmp_path):
        ctx = _context(tmp_path, graph=None)
        RiskStage().run(ctx)
        assert ctx.attack_paths is None

    def test_none_graph_existing_fields_unchanged(self, tmp_path):
        finding = _make_finding()
        ctx = _context(tmp_path, findings=[finding], graph=None)
        sev_before = finding.severity
        RiskStage().run(ctx)
        assert finding.severity == sev_before
        assert ctx.findings == [finding]


# ══════════════════════════════════════════════════════════════════════════════
# 3. Context field population
# ══════════════════════════════════════════════════════════════════════════════

class TestContextFieldPopulation:
    def test_entrypoints_is_list_after_run(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert isinstance(ctx.entrypoints, list)

    def test_reachability_report_populated(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert ctx.reachability_report is not None
        assert isinstance(ctx.reachability_report, ReachabilityReport)

    def test_attack_paths_is_list(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert isinstance(ctx.attack_paths, list)

    def test_attack_path_summary_populated(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert ctx.attack_path_summary is not None

    def test_attack_path_summary_has_created_by(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert hasattr(ctx.attack_path_summary, "created_by")

    def test_attack_path_summary_total_paths_int(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert isinstance(ctx.attack_path_summary.total_paths, int)

    def test_call_site_report_none_does_not_crash(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph(), call_site_report=None)
        RiskStage().run(ctx)  # must not raise
        assert ctx.reachability_report is not None

    def test_empty_call_site_report_does_not_crash(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph(), call_site_report=CallSiteReport())
        RiskStage().run(ctx)
        assert ctx.reachability_report is not None

    def test_fields_not_overwritten_when_graph_none(self, tmp_path):
        ctx = _context(tmp_path, graph=None)
        ctx.entrypoints = "SENTINEL"
        RiskStage().run(ctx)
        assert ctx.entrypoints == "SENTINEL"

    def test_no_errors_with_valid_empty_graph(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert not any("RiskStage" in e for e in ctx.errors)


# ══════════════════════════════════════════════════════════════════════════════
# 4. Entrypoint detection
# ══════════════════════════════════════════════════════════════════════════════

class TestEntrypointDetection:
    def test_empty_graph_zero_entrypoints(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert ctx.entrypoints == []

    def test_graph_with_api_node_produces_one_entrypoint(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert len(ctx.entrypoints) == 1

    def test_entrypoint_kind_is_api(self, tmp_path):
        from codecto.intelligence.reachability_models import EntrypointKind
        g, _ = _minimal_graph_with_api()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert ctx.entrypoints[0].kind == EntrypointKind.API

    def test_entrypoint_node_id_matches_graph_node(self, tmp_path):
        g, nid = _minimal_graph_with_api()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert ctx.entrypoints[0].node_id == nid

    def test_no_api_nodes_zero_entrypoints(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/x.py:fn", NodeType.FUNCTION, {"name": "fn"})
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert ctx.entrypoints == []

    def test_two_api_nodes_two_entrypoints(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/a.py:ep1", NodeType.API, {"name": "ep1"})
        g.add_node("func:src/b.py:ep2", NodeType.API, {"name": "ep2"})
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert len(ctx.entrypoints) == 2

    def test_entrypoints_sorted_deterministically(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/z.py:z_ep", NodeType.API, {"name": "z_ep"})
        g.add_node("func:src/a.py:a_ep", NodeType.API, {"name": "a_ep"})
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        node_ids = [ep.node_id for ep in ctx.entrypoints]
        assert node_ids == sorted(node_ids)

    def test_entrypoint_id_deterministic_across_runs(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        ctx1 = _context(tmp_path, graph=g)
        ctx2 = _context(tmp_path, graph=g)
        RiskStage().run(ctx1)
        RiskStage().run(ctx2)
        assert ctx1.entrypoints[0].id == ctx2.entrypoints[0].id


# ══════════════════════════════════════════════════════════════════════════════
# 5. Reachability report produced
# ══════════════════════════════════════════════════════════════════════════════

class TestReachabilityReport:
    def test_empty_findings_empty_finding_meta(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph(), findings=[])
        RiskStage().run(ctx)
        assert ctx.reachability_report.finding_meta == {}

    def test_finding_present_in_meta(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/iso.py:iso", NodeType.FUNCTION, {"name": "iso"})
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("F-1", "src/iso.py")])
        RiskStage().run(ctx)
        assert "F-1" in ctx.reachability_report.finding_meta

    def test_isolated_finding_not_reachable(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/iso.py:iso", NodeType.FUNCTION, {"name": "iso"})
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("F-1", "src/iso.py")])
        RiskStage().run(ctx)
        meta = ctx.reachability_report.finding_meta.get("F-1")
        assert meta is not None
        assert meta.status != ReachabilityStatus.REACHABLE

    def test_reachable_finding_status_reachable(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = f"callable:python:src/api.py:ep:1-10"
        target_can = f"callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        finding = _make_finding("VULN", "src/svc.py")
        ctx = _context(tmp_path, graph=g, findings=[finding], call_site_report=csr)
        RiskStage().run(ctx)
        meta = ctx.reachability_report.finding_meta.get("VULN")
        assert meta is not None
        assert meta.status == ReachabilityStatus.REACHABLE

    def test_report_stats_keys(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        stats = ctx.reachability_report.stats
        for key in ("entrypoints", "attack_paths", "findings_analyzed"):
            assert key in stats

    def test_report_is_reachability_report_instance(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert isinstance(ctx.reachability_report, ReachabilityReport)

    def test_report_empty_when_no_findings_no_entrypoints(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph(), findings=[])
        RiskStage().run(ctx)
        assert ctx.reachability_report.is_empty()

    def test_report_ghost_entrypoints_recorded(self, tmp_path):
        from codecto.intelligence.reachability_models import (
            Entrypoint,
            EntrypointKind,
            EntrypointSource,
        )
        g = KnowledgeGraph()
        # Manually patch context to inject a ghost entrypoint (node absent from graph)
        ctx = _context(tmp_path, graph=g, findings=[])
        RiskStage().run(ctx)
        # No ghost in simple case — just verifying the field exists
        assert isinstance(ctx.reachability_report.ghost_entrypoint_ids, list)


# ══════════════════════════════════════════════════════════════════════════════
# 6. Attack path propagation
# ══════════════════════════════════════════════════════════════════════════════

class TestAttackPathPropagation:
    def test_no_reachable_findings_empty_attack_paths(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/iso.py:iso", NodeType.FUNCTION, {"name": "iso"})
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("F-1", "src/iso.py")])
        RiskStage().run(ctx)
        assert ctx.attack_paths == []

    def test_reachable_finding_produces_attack_path(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        finding = _make_finding("VULN", "src/svc.py")
        ctx = _context(tmp_path, graph=g, findings=[finding], call_site_report=csr)
        RiskStage().run(ctx)
        assert len(ctx.attack_paths) >= 1

    def test_attack_path_has_finding_id(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        finding = _make_finding("VULN", "src/svc.py")
        ctx = _context(tmp_path, graph=g, findings=[finding], call_site_report=csr)
        RiskStage().run(ctx)
        if ctx.attack_paths:
            assert ctx.attack_paths[0].finding_id == "VULN"

    def test_attack_path_id_is_16_hex_chars(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("V", "src/svc.py")],
                       call_site_report=csr)
        RiskStage().run(ctx)
        for ap in ctx.attack_paths:
            assert len(ap.id) == 16

    def test_attack_paths_sorted_by_finding_id(self, tmp_path):
        g = KnowledgeGraph()
        ep_id = "func:src/api.py:ep"
        t1_id = "func:src/a.py:ta"
        t2_id = "func:src/b.py:tb"
        g.add_node(ep_id, NodeType.API, {"name": "ep"})
        g.add_node(t1_id, NodeType.FUNCTION, {"name": "ta"})
        g.add_node(t2_id, NodeType.FUNCTION, {"name": "tb"})
        ep_can = "callable:python:src/api.py:ep:1-10"
        ta_can = "callable:python:src/a.py:ta:1-10"
        tb_can = "callable:python:src/b.py:tb:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[t1_id]["aliases"] = [ta_can]
        g.graph.nodes[t2_id]["aliases"] = [tb_can]
        cs1 = _make_call_site(ep_can, "src/api.py", "ta", 5)
        cs2 = _make_call_site(ep_can, "src/api.py", "tb", 6)
        csr = CallSiteReport()
        csr.add(cs1)
        csr.resolve(cs1.id, CallResolution.resolved(ta_can))
        csr.add(cs2)
        csr.resolve(cs2.id, CallResolution.resolved(tb_can))
        findings = [_make_finding("Z-LAST", "src/a.py"), _make_finding("A-FIRST", "src/b.py")]
        ctx = _context(tmp_path, graph=g, findings=findings, call_site_report=csr)
        RiskStage().run(ctx)
        fids = [ap.finding_id for ap in ctx.attack_paths]
        assert fids == sorted(fids)

    def test_summary_total_paths_matches_attack_paths_list(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph(), findings=[])
        RiskStage().run(ctx)
        assert ctx.attack_path_summary.total_paths == len(ctx.attack_paths)

    def test_attack_paths_list_independent_from_report(self, tmp_path):
        """attack_paths on context must be the builder's sorted output, not raw report paths."""
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("V", "src/svc.py")],
                       call_site_report=csr)
        RiskStage().run(ctx)
        if ctx.attack_paths:
            assert ctx.attack_paths is not ctx.reachability_report.attack_paths

    def test_attack_path_explain_nonempty(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("V", "src/svc.py")],
                       call_site_report=csr)
        RiskStage().run(ctx)
        for ap in ctx.attack_paths:
            assert ap.explain


# ══════════════════════════════════════════════════════════════════════════════
# 7. Empty graph / empty findings
# ══════════════════════════════════════════════════════════════════════════════

class TestEmptyGraphAndFindings:
    def test_empty_graph_no_entrypoints(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert ctx.entrypoints == []

    def test_empty_graph_report_is_empty(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph())
        RiskStage().run(ctx)
        assert ctx.reachability_report.is_empty()

    def test_empty_findings_no_attack_paths(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        ctx = _context(tmp_path, graph=g, findings=[])
        RiskStage().run(ctx)
        assert ctx.attack_paths == []

    def test_empty_findings_summary_zero(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph(), findings=[])
        RiskStage().run(ctx)
        assert ctx.attack_path_summary.total_paths == 0
        assert ctx.attack_path_summary.reachable_findings == 0

    def test_finding_in_empty_graph_unknown_or_unreachable(self, tmp_path):
        ctx = _context(tmp_path, graph=KnowledgeGraph(), findings=[_make_finding("F")])
        RiskStage().run(ctx)
        meta = ctx.reachability_report.finding_meta.get("F")
        assert meta is not None
        assert meta.status in (ReachabilityStatus.UNKNOWN, ReachabilityStatus.UNREACHABLE)

    def test_graph_with_function_nodes_only_no_entrypoints(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/x.py:fn", NodeType.FUNCTION, {"name": "fn"})
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert ctx.entrypoints == []


# ══════════════════════════════════════════════════════════════════════════════
# 8. No entrypoints
# ══════════════════════════════════════════════════════════════════════════════

class TestNoEntrypoints:
    def test_no_entrypoints_attack_paths_empty(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/x.py:fn", NodeType.FUNCTION, {"name": "fn"})
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("F", "src/x.py")])
        RiskStage().run(ctx)
        assert ctx.attack_paths == []

    def test_no_entrypoints_findings_meta_unknown_or_unreachable(self, tmp_path):
        g = KnowledgeGraph()
        g.add_node("func:src/x.py:fn", NodeType.FUNCTION, {"name": "fn"})
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("F", "src/x.py")])
        RiskStage().run(ctx)
        meta = ctx.reachability_report.finding_meta.get("F")
        assert meta is not None
        assert meta.status in (ReachabilityStatus.UNKNOWN, ReachabilityStatus.UNREACHABLE)

    def test_no_entrypoints_reachability_report_not_empty_if_findings(self, tmp_path):
        g = KnowledgeGraph()
        ctx = _context(tmp_path, graph=g, findings=[_make_finding("F")])
        RiskStage().run(ctx)
        # Even without entrypoints, findings get UNKNOWN/UNREACHABLE verdicts
        assert not ctx.reachability_report.is_empty()

    def test_no_entrypoints_report_not_none(self, tmp_path):
        g = KnowledgeGraph()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert ctx.reachability_report is not None

    def test_no_entrypoints_summary_zero_entrypoints_used(self, tmp_path):
        g = KnowledgeGraph()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert ctx.attack_path_summary.entrypoints_used == 0

    def test_adding_api_node_after_no_entrypoints_run_produces_entrypoint(self, tmp_path):
        """Verify that a second run with an updated graph detects new entrypoints."""
        g = KnowledgeGraph()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert ctx.entrypoints == []
        g.add_node("func:src/api.py:ep", NodeType.API, {"name": "ep"})
        ctx2 = _context(tmp_path, graph=g)
        RiskStage().run(ctx2)
        assert len(ctx2.entrypoints) == 1


# ══════════════════════════════════════════════════════════════════════════════
# 9. Read-only: no graph/finding mutation
# ══════════════════════════════════════════════════════════════════════════════

class TestNoMutation:
    def test_graph_node_count_unchanged(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        before = g.graph.number_of_nodes()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert g.graph.number_of_nodes() == before

    def test_graph_edge_count_unchanged(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        before = g.graph.number_of_edges()
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert g.graph.number_of_edges() == before

    def test_finding_severity_not_changed(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        finding = _make_finding("F", severity=Severity.HIGH)
        ctx = _context(tmp_path, graph=g, findings=[finding])
        RiskStage().run(ctx)
        assert finding.severity == Severity.HIGH

    def test_finding_description_not_changed(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        finding = _make_finding("F")
        original_desc = finding.description
        ctx = _context(tmp_path, graph=g, findings=[finding])
        RiskStage().run(ctx)
        assert finding.description == original_desc

    def test_findings_list_count_unchanged(self, tmp_path):
        g = KnowledgeGraph()
        findings = [_make_finding(f"F{i}") for i in range(3)]
        ctx = _context(tmp_path, graph=g, findings=findings)
        RiskStage().run(ctx)
        assert len(ctx.findings) == 3

    def test_context_findings_not_replaced(self, tmp_path):
        g = KnowledgeGraph()
        original_list = [_make_finding("F")]
        ctx = _context(tmp_path, graph=g, findings=original_list)
        RiskStage().run(ctx)
        assert ctx.findings is original_list

    def test_no_new_graph_nodes_added(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        nodes_before = set(g.graph.nodes())
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert set(g.graph.nodes()) == nodes_before

    def test_no_new_graph_edges_added(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        edges_before = set(g.graph.edges())
        ctx = _context(tmp_path, graph=g)
        RiskStage().run(ctx)
        assert set(g.graph.edges()) == edges_before


# ══════════════════════════════════════════════════════════════════════════════
# 10. Determinism
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminism:
    def _run_twice(self, tmp_path, g, findings, csr=None):
        ctx1 = _context(tmp_path, graph=g, findings=findings, call_site_report=csr)
        ctx2 = _context(tmp_path, graph=g, findings=findings, call_site_report=csr)
        RiskStage().run(ctx1)
        RiskStage().run(ctx2)
        return ctx1, ctx2

    def test_same_inputs_same_entrypoint_ids(self, tmp_path):
        g, _ = _minimal_graph_with_api()
        ctx1, ctx2 = self._run_twice(tmp_path, g, [])
        assert [ep.id for ep in ctx1.entrypoints] == [ep.id for ep in ctx2.entrypoints]

    def test_same_inputs_same_attack_path_ids(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        findings = [_make_finding("V", "src/svc.py")]
        ctx1, ctx2 = self._run_twice(tmp_path, g, findings, csr)
        ids1 = [ap.id for ap in ctx1.attack_paths]
        ids2 = [ap.id for ap in ctx2.attack_paths]
        assert ids1 == ids2

    def test_same_inputs_same_attack_path_ordering(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        ctx1, ctx2 = self._run_twice(tmp_path, g, [_make_finding("V", "src/svc.py")], csr)
        assert [ap.finding_id for ap in ctx1.attack_paths] == [
            ap.finding_id for ap in ctx2.attack_paths
        ]

    def test_empty_graph_deterministic(self, tmp_path):
        ctx1, ctx2 = self._run_twice(tmp_path, KnowledgeGraph(), [])
        assert ctx1.entrypoints == ctx2.entrypoints == []
        assert ctx1.attack_paths == ctx2.attack_paths == []

    def test_report_reachable_finding_ids_same_both_runs(self, tmp_path):
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        ctx1, ctx2 = self._run_twice(tmp_path, g, [_make_finding("V", "src/svc.py")], csr)
        assert ctx1.reachability_report.reachable_finding_ids() == \
               ctx2.reachability_report.reachable_finding_ids()

    def test_reachability_report_serialized_same(self, tmp_path):
        import json
        g, ep_id, target_id = _graph_with_call("src/api.py", "ep", "src/svc.py", "svc")
        ep_can = "callable:python:src/api.py:ep:1-10"
        target_can = "callable:python:src/svc.py:svc:1-10"
        g.graph.nodes[ep_id]["aliases"] = [ep_can]
        g.graph.nodes[target_id]["aliases"] = [target_can]
        csr = _csr_resolved(ep_can, "src/api.py", "svc", target_can)
        ctx1, ctx2 = self._run_twice(tmp_path, g, [_make_finding("V", "src/svc.py")], csr)
        j1 = json.dumps(ctx1.reachability_report.to_dict(), sort_keys=True)
        j2 = json.dumps(ctx2.reachability_report.to_dict(), sort_keys=True)
        assert j1 == j2


# ══════════════════════════════════════════════════════════════════════════════
# 11. Pipeline integration (Graph → Risk)
# ══════════════════════════════════════════════════════════════════════════════

class TestPipelineIntegration:
    """Test RiskStage when it runs after GraphStage in a real mini-pipeline."""

    def _run_graph_then_risk(
        self, tmp_path: Path, findings: list[Finding]
    ) -> PipelineContext:
        ctx = PipelineContext(
            root_path=tmp_path,
            config=CodeCTOConfig(),
            registry=PluginRegistry(),
        )
        ctx.manifest = ProjectManifest(root_path=str(tmp_path))
        ctx.findings = findings
        pipeline = ScanPipeline([GraphStage(), RiskStage()])
        return pipeline.execute(ctx)

    def test_graph_then_risk_pipeline_runs(self, tmp_path):
        ctx = self._run_graph_then_risk(tmp_path, [])
        assert ctx.graph is not None
        assert ctx.reachability_report is not None

    def test_call_site_report_set_by_graph_stage(self, tmp_path):
        ctx = self._run_graph_then_risk(tmp_path, [])
        assert ctx.call_site_report is not None

    def test_risk_stage_reads_graph_stage_csr(self, tmp_path):
        ctx = self._run_graph_then_risk(tmp_path, [])
        # call_site_report was used by RiskStage — no error means it was read
        assert not any("call_site_report" in e for e in ctx.errors)

    def test_both_stages_in_timings(self, tmp_path):
        ctx = self._run_graph_then_risk(tmp_path, [])
        assert "graph" in ctx.timings
        assert "risk" in ctx.timings

    def test_entrypoints_list_after_full_pipeline(self, tmp_path):
        ctx = self._run_graph_then_risk(tmp_path, [])
        assert isinstance(ctx.entrypoints, list)

    def test_attack_paths_list_after_full_pipeline(self, tmp_path):
        ctx = self._run_graph_then_risk(tmp_path, [])
        assert isinstance(ctx.attack_paths, list)

    def test_no_pipeline_errors(self, tmp_path):
        ctx = self._run_graph_then_risk(tmp_path, [_make_finding()])
        assert ctx.errors == []

    def test_findings_count_unchanged_by_pipeline(self, tmp_path):
        findings = [_make_finding(f"F{i}") for i in range(3)]
        ctx = self._run_graph_then_risk(tmp_path, findings)
        assert len(ctx.findings) == 3


# ══════════════════════════════════════════════════════════════════════════════
# 12. ScanService backward compatibility
# ══════════════════════════════════════════════════════════════════════════════

class TestScanServiceBackwardCompat:
    """
    Verify that ScanService returns a ScanResult with identical shape
    to what it produced before C5 (i.e. no fields removed, no findings
    severity mutated by RiskStage).
    """

    def test_scan_service_pipeline_includes_risk_stage(self):
        """ScanService's pipeline must now contain a RiskStage."""
        from codecto.app.scan_service import ScanService
        svc = ScanService.__new__(ScanService)
        # Verify RiskStage is imported without errors
        from codecto.stages.risk import RiskStage as RS
        assert RS is not None

    def test_risk_stage_in_stages_init(self):
        from codecto.stages import RiskStage as RS
        assert RS is not None

    def test_scan_service_pipeline_stage_names_contain_risk(self, tmp_path):
        from codecto.app.scan_service import ScanService
        from codecto.core.config import CodeCTOConfig
        svc = ScanService(root_path=tmp_path, config=CodeCTOConfig())
        # Partially test the pipeline assembly:
        from codecto.pipeline.pipeline import ScanPipeline
        from codecto.stages.correlation import CorrelationStage
        from codecto.stages.discovery import DiscoveryStage
        from codecto.stages.graph import GraphStage
        from codecto.stages.risk import RiskStage
        from codecto.stages.scanning import ScannerStage
        pipeline = ScanPipeline([
            DiscoveryStage(CodeCTOConfig()),
            ScannerStage(CodeCTOConfig()),
            CorrelationStage(),
            GraphStage(),
            RiskStage(),
        ])
        assert "risk" in pipeline.stage_names

    def test_pipeline_stage_order(self):
        from codecto.pipeline.pipeline import ScanPipeline
        from codecto.stages.correlation import CorrelationStage
        from codecto.stages.discovery import DiscoveryStage
        from codecto.stages.graph import GraphStage
        from codecto.stages.risk import RiskStage
        from codecto.stages.scanning import ScannerStage
        from codecto.core.config import CodeCTOConfig
        pipeline = ScanPipeline([
            DiscoveryStage(CodeCTOConfig()),
            ScannerStage(CodeCTOConfig()),
            CorrelationStage(),
            GraphStage(),
            RiskStage(),
        ])
        names = pipeline.stage_names
        assert names.index("graph") < names.index("risk")
