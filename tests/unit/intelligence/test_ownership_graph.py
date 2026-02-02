"""
Phase D1 — OwnershipGraphBuilder & query helper tests.

Coverage plan
─────────────
1.  OwnershipBuildResult fields and properties           —  6 tests
2.  TEAM node creation (CODEOWNERS / Service Metadata)   —  8 tests
3.  OWNER node creation (Git History / Git Blame)        —  8 tests
4.  OWNS edge creation                                   —  8 tests
5.  RESPONSIBLE_FOR edge creation                        —  8 tests
6.  Ownership provenance (AnalysisEvidence)              —  8 tests
7.  Multiple findings — same owner coalesces             —  6 tests
8.  Multiple owners — separate nodes                     —  6 tests
9.  Missing location — no RESPONSIBLE_FOR edge           —  4 tests
10. Deterministic output                                 —  4 tests
11. findings_for_owner() query helper                    —  8 tests
12. files_for_owner() query helper                       —  8 tests
13. Edge type constants                                   —  4 tests
14. format_owner_id ID builder                           —  4 tests
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)
from codecto.intelligence.analysis_provenance import AnalysisEvidence, EvidenceKind
from codecto.intelligence.graph import EdgeType, KnowledgeGraph, NodeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.intelligence.ownership_graph import (
    OwnershipBuildResult,
    OwnershipGraphBuilder,
    files_for_owner,
    findings_for_owner,
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _make_finding(
    fid: str = "F-001",
    file_path: str = "src/app.py",
    line: int = 10,
    owner: str | None = None,
    method: str | None = None,
) -> Finding:
    f = Finding(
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
    if owner is not None:
        f.owner = owner
    if method is not None:
        f.metadata["ownership_resolution_method"] = method
    return f


def _make_graph() -> KnowledgeGraph:
    return KnowledgeGraph()


def _builder(graph: KnowledgeGraph | None = None) -> OwnershipGraphBuilder:
    return OwnershipGraphBuilder(graph or _make_graph())


# ══════════════════════════════════════════════════════════════════════════════
# 1. OwnershipBuildResult
# ══════════════════════════════════════════════════════════════════════════════

class TestOwnershipBuildResult:
    def test_default_all_zero(self):
        r = OwnershipBuildResult()
        assert r.team_node_ids == ()
        assert r.owner_node_ids == ()
        assert r.owns_edge_count == 0
        assert r.responsible_for_edge_count == 0
        assert r.findings_processed == 0

    def test_total_nodes_sums_team_and_owner(self):
        r = OwnershipBuildResult(
            team_node_ids=("team:a", "team:b"),
            owner_node_ids=("owner:c",),
        )
        assert r.total_nodes == 3

    def test_total_nodes_zero_when_empty(self):
        assert OwnershipBuildResult().total_nodes == 0

    def test_result_is_frozen(self):
        r = OwnershipBuildResult()
        with pytest.raises((AttributeError, TypeError)):
            r.owns_edge_count = 99  # type: ignore[misc]

    def test_build_returns_result_instance(self):
        graph = _make_graph()
        finding = _make_finding(owner="Unknown", method="Fallback")
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([finding])
        assert isinstance(result, OwnershipBuildResult)

    def test_findings_processed_matches_input_count(self):
        graph = _make_graph()
        findings = [_make_finding(f"F-{i}", owner="Unknown", method="Fallback") for i in range(5)]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.findings_processed == 5


# ══════════════════════════════════════════════════════════════════════════════
# 2. TEAM node creation (CODEOWNERS / Service Metadata / Fallback)
# ══════════════════════════════════════════════════════════════════════════════

class TestTeamNodeCreation:
    def _build(self, owner: str, method: str) -> tuple[KnowledgeGraph, OwnershipBuildResult]:
        graph = _make_graph()
        finding = _make_finding(owner=owner, method=method)
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([finding])
        return graph, result

    def test_codeowners_creates_team_node(self):
        graph, result = self._build("@backend", "CODEOWNERS")
        assert "team:@backend" in graph.graph
        assert len(result.team_node_ids) == 1

    def test_service_metadata_creates_team_node(self):
        graph, result = self._build("svc-team", "Service Metadata")
        assert "team:svc-team" in graph.graph

    def test_fallback_creates_team_unknown_node(self):
        graph, result = self._build("Unknown", "Fallback")
        assert "team:Unknown" in graph.graph

    def test_team_node_type_attribute(self):
        graph, _ = self._build("@frontend", "CODEOWNERS")
        assert graph.graph.nodes["team:@frontend"]["type"] == NodeType.TEAM

    def test_team_node_name_attribute(self):
        graph, _ = self._build("@frontend", "CODEOWNERS")
        assert graph.graph.nodes["team:@frontend"]["name"] == "@frontend"

    def test_team_node_resolution_method_attribute(self):
        graph, _ = self._build("@frontend", "CODEOWNERS")
        assert graph.graph.nodes["team:@frontend"]["resolution_method"] == "CODEOWNERS"

    def test_team_node_not_owner_node(self):
        graph, result = self._build("@backend", "CODEOWNERS")
        assert len(result.owner_node_ids) == 0

    def test_team_node_id_uses_format_team_id(self):
        _, result = self._build("@security", "CODEOWNERS")
        expected = GraphIdResolver.format_team_id("@security")
        assert expected in result.team_node_ids


# ══════════════════════════════════════════════════════════════════════════════
# 3. OWNER node creation (Git History / Git Blame)
# ══════════════════════════════════════════════════════════════════════════════

class TestOwnerNodeCreation:
    def _build(self, owner: str, method: str) -> tuple[KnowledgeGraph, OwnershipBuildResult]:
        graph = _make_graph()
        finding = _make_finding(owner=owner, method=method)
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([finding])
        return graph, result

    def test_git_history_creates_owner_node(self):
        graph, result = self._build("Alice Smith", "Git History")
        assert "owner:Alice Smith" in graph.graph
        assert len(result.owner_node_ids) == 1

    def test_git_blame_creates_owner_node(self):
        graph, result = self._build("Bob Jones", "Git Blame")
        assert "owner:Bob Jones" in graph.graph

    def test_owner_node_type_attribute(self):
        graph, _ = self._build("Charlie", "Git History")
        assert graph.graph.nodes["owner:Charlie"]["type"] == NodeType.OWNER

    def test_owner_node_name_attribute(self):
        graph, _ = self._build("Dave", "Git Blame")
        assert graph.graph.nodes["owner:Dave"]["name"] == "Dave"

    def test_owner_node_resolution_method_attribute(self):
        graph, _ = self._build("Eve", "Git History")
        assert graph.graph.nodes["owner:Eve"]["resolution_method"] == "Git History"

    def test_owner_node_not_team_node(self):
        graph, result = self._build("Alice", "Git History")
        assert len(result.team_node_ids) == 0

    def test_owner_node_id_uses_format_owner_id(self):
        _, result = self._build("Frank", "Git Blame")
        expected = GraphIdResolver.format_owner_id("Frank")
        assert expected in result.owner_node_ids

    def test_owner_node_id_scheme(self):
        graph, _ = self._build("Grace", "Git History")
        assert "owner:Grace" in graph.graph
        assert "team:Grace" not in graph.graph


# ══════════════════════════════════════════════════════════════════════════════
# 4. OWNS edge creation
# ══════════════════════════════════════════════════════════════════════════════

class TestOwnsEdge:
    def _build(
        self, owner: str = "@team", method: str = "CODEOWNERS"
    ) -> tuple[KnowledgeGraph, Finding, OwnershipBuildResult]:
        graph = _make_graph()
        finding = _make_finding(owner=owner, method=method)
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([finding])
        return graph, finding, result

    def test_owns_edge_exists(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        assert graph.graph.has_edge(team_id, finding.id)

    def test_owns_edge_type(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        edata = graph.graph.edges[team_id, finding.id]
        assert edata["type"] == EdgeType.OWNS

    def test_owns_edge_carries_method(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        edata = graph.graph.edges[team_id, finding.id]
        assert edata["method"] == "CODEOWNERS"

    def test_owns_edge_carries_evidence(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        edata = graph.graph.edges[team_id, finding.id]
        assert "evidence" in edata
        assert isinstance(edata["evidence"], dict)

    def test_owns_edge_count_matches_findings(self):
        graph = _make_graph()
        findings = [_make_finding(f"F-{i}", owner="@team", method="CODEOWNERS") for i in range(4)]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.owns_edge_count == 4

    def test_owns_edge_for_owner_node(self):
        graph, finding, _ = self._build("Alice", "Git History")
        owner_id = GraphIdResolver.format_owner_id("Alice")
        assert graph.graph.has_edge(owner_id, finding.id)

    def test_owns_edge_direction(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        # Direction: team → finding (not finding → team)
        assert not graph.graph.has_edge(finding.id, team_id)

    def test_owns_edge_evidence_has_owner_ref(self):
        graph, finding, _ = self._build("@team", "CODEOWNERS")
        team_id = GraphIdResolver.format_team_id("@team")
        edata = graph.graph.edges[team_id, finding.id]
        evidence = AnalysisEvidence.from_dict(edata["evidence"])
        owner_refs = evidence.ref_ids(EvidenceKind.OWNER)
        assert "@team" in owner_refs


# ══════════════════════════════════════════════════════════════════════════════
# 5. RESPONSIBLE_FOR edge creation
# ══════════════════════════════════════════════════════════════════════════════

class TestResponsibleForEdge:
    def _build(
        self,
        owner: str = "@team",
        method: str = "CODEOWNERS",
        file_path: str = "src/app.py",
    ) -> tuple[KnowledgeGraph, Finding, OwnershipBuildResult]:
        graph = _make_graph()
        finding = _make_finding(file_path=file_path, owner=owner, method=method)
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([finding])
        return graph, finding, result

    def test_responsible_for_edge_exists(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        file_id = GraphIdResolver.format_file_id("src/app.py")
        assert graph.graph.has_edge(team_id, file_id)

    def test_responsible_for_edge_type(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        file_id = GraphIdResolver.format_file_id("src/app.py")
        edata = graph.graph.edges[team_id, file_id]
        assert edata["type"] == EdgeType.RESPONSIBLE_FOR

    def test_responsible_for_edge_carries_method(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        file_id = GraphIdResolver.format_file_id("src/app.py")
        edata = graph.graph.edges[team_id, file_id]
        assert edata["method"] == "CODEOWNERS"

    def test_responsible_for_edge_count(self):
        graph = _make_graph()
        findings = [
            _make_finding(f"F-{i}", file_path=f"src/f{i}.py", owner="@t", method="CODEOWNERS")
            for i in range(3)
        ]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.responsible_for_edge_count == 3

    def test_file_node_created_if_missing(self):
        graph, _, _ = self._build()
        file_id = GraphIdResolver.format_file_id("src/app.py")
        assert file_id in graph.graph

    def test_file_node_type(self):
        graph, _, _ = self._build()
        file_id = GraphIdResolver.format_file_id("src/app.py")
        assert graph.graph.nodes[file_id]["type"] == NodeType.FILE

    def test_responsible_for_for_owner_node(self):
        graph, _, _ = self._build("Alice", "Git History")
        owner_id = GraphIdResolver.format_owner_id("Alice")
        file_id = GraphIdResolver.format_file_id("src/app.py")
        assert graph.graph.has_edge(owner_id, file_id)

    def test_responsible_for_edge_evidence(self):
        graph, finding, _ = self._build()
        team_id = GraphIdResolver.format_team_id("@team")
        file_id = GraphIdResolver.format_file_id("src/app.py")
        edata = graph.graph.edges[team_id, file_id]
        assert "evidence" in edata


# ══════════════════════════════════════════════════════════════════════════════
# 6. Ownership provenance (AnalysisEvidence on nodes)
# ══════════════════════════════════════════════════════════════════════════════

class TestOwnershipProvenance:
    def _build_team(self) -> tuple[KnowledgeGraph, OwnershipBuildResult]:
        graph = _make_graph()
        finding = _make_finding(owner="@sec", method="CODEOWNERS")
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([finding])
        return graph, result

    def test_team_node_has_evidence_property(self):
        graph, _ = self._build_team()
        assert "evidence" in graph.graph.nodes["team:@sec"]

    def test_team_node_evidence_is_dict(self):
        graph, _ = self._build_team()
        assert isinstance(graph.graph.nodes["team:@sec"]["evidence"], dict)

    def test_team_node_evidence_round_trips(self):
        graph, _ = self._build_team()
        raw = graph.graph.nodes["team:@sec"]["evidence"]
        restored = AnalysisEvidence.from_dict(raw)
        assert isinstance(restored, AnalysisEvidence)
        assert len(restored) > 0

    def test_team_node_evidence_has_owner_ref(self):
        graph, _ = self._build_team()
        raw = graph.graph.nodes["team:@sec"]["evidence"]
        evidence = AnalysisEvidence.from_dict(raw)
        owner_refs = evidence.ref_ids(EvidenceKind.OWNER)
        assert "@sec" in owner_refs

    def test_team_node_evidence_has_heuristic_ref(self):
        graph, _ = self._build_team()
        raw = graph.graph.nodes["team:@sec"]["evidence"]
        evidence = AnalysisEvidence.from_dict(raw)
        heuristic_refs = evidence.ref_ids(EvidenceKind.HEURISTIC)
        assert any("CODEOWNERS" in r for r in heuristic_refs)

    def test_owner_node_has_evidence_property(self):
        graph = _make_graph()
        finding = _make_finding(owner="Alice", method="Git History")
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([finding])
        assert "evidence" in graph.graph.nodes["owner:Alice"]

    def test_evidence_producer_set(self):
        graph = _make_graph()
        finding = _make_finding(owner="@team", method="CODEOWNERS")
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([finding])
        raw = graph.graph.nodes["team:@team"]["evidence"]
        evidence = AnalysisEvidence.from_dict(raw)
        assert evidence.producer == "ownership_graph_builder.v1"

    def test_edge_evidence_round_trips(self):
        graph = _make_graph()
        finding = _make_finding(owner="@team", method="CODEOWNERS")
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([finding])
        team_id = GraphIdResolver.format_team_id("@team")
        raw = graph.graph.edges[team_id, finding.id]["evidence"]
        restored = AnalysisEvidence.from_dict(raw)
        assert len(restored) > 0


# ══════════════════════════════════════════════════════════════════════════════
# 7. Multiple findings — same owner coalesces
# ══════════════════════════════════════════════════════════════════════════════

class TestMultipleFindingsSameOwner:
    def test_single_team_node_for_same_owner(self):
        graph = _make_graph()
        f1 = _make_finding("F-A1", owner="@team", method="CODEOWNERS")
        f2 = _make_finding("F-A2", owner="@team", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([f1, f2])
        assert len(result.team_node_ids) == 1
        assert "team:@team" in result.team_node_ids

    def test_both_finds_have_owns_edge(self):
        graph = _make_graph()
        f1 = _make_finding("F-B1", owner="@team", method="CODEOWNERS")
        f2 = _make_finding("F-B2", owner="@team", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([f1, f2])
        team_id = GraphIdResolver.format_team_id("@team")
        assert graph.graph.has_edge(team_id, "F-B1")
        assert graph.graph.has_edge(team_id, "F-B2")

    def test_owns_edge_count_equals_finding_count(self):
        graph = _make_graph()
        findings = [_make_finding(f"F-C{i}", owner="@t", method="CODEOWNERS") for i in range(3)]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.owns_edge_count == 3

    def test_same_file_responsible_for_not_duplicated_in_graph(self):
        """NetworkX silently updates duplicate edges (last write wins)."""
        graph = _make_graph()
        f1 = _make_finding("F-D1", "src/a.py", owner="@t", method="CODEOWNERS")
        f2 = _make_finding("F-D2", "src/a.py", owner="@t", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([f1, f2])
        team_id = GraphIdResolver.format_team_id("@t")
        file_id = GraphIdResolver.format_file_id("src/a.py")
        # Graph has exactly one edge from team to file
        assert graph.graph.has_edge(team_id, file_id)
        assert result.responsible_for_edge_count == 2  # builder counts writes

    def test_build_result_findings_processed(self):
        graph = _make_graph()
        findings = [_make_finding(f"F-E{i}", owner="@t", method="CODEOWNERS") for i in range(4)]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.findings_processed == 4

    def test_empty_findings_list(self):
        graph = _make_graph()
        result = OwnershipGraphBuilder(graph).build([])
        assert result.total_nodes == 0
        assert result.owns_edge_count == 0
        assert result.findings_processed == 0


# ══════════════════════════════════════════════════════════════════════════════
# 8. Multiple owners — separate nodes
# ══════════════════════════════════════════════════════════════════════════════

class TestMultipleOwners:
    def test_two_team_nodes_for_two_owners(self):
        graph = _make_graph()
        f1 = _make_finding("F-M1", owner="@auth", method="CODEOWNERS")
        f2 = _make_finding("F-M2", owner="@api", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([f1, f2])
        assert "team:@auth" in result.team_node_ids
        assert "team:@api" in result.team_node_ids

    def test_team_and_owner_nodes_mixed(self):
        graph = _make_graph()
        f1 = _make_finding("F-N1", owner="@auth", method="CODEOWNERS")
        f2 = _make_finding("F-N2", owner="Alice", method="Git History")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([f1, f2])
        assert len(result.team_node_ids) == 1
        assert len(result.owner_node_ids) == 1

    def test_separate_owns_edges_per_owner(self):
        graph = _make_graph()
        f1 = _make_finding("F-O1", owner="@a", method="CODEOWNERS")
        f2 = _make_finding("F-O2", owner="@b", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([f1, f2])
        assert graph.graph.has_edge("team:@a", "F-O1")
        assert graph.graph.has_edge("team:@b", "F-O2")
        assert not graph.graph.has_edge("team:@a", "F-O2")
        assert not graph.graph.has_edge("team:@b", "F-O1")

    def test_separate_responsible_for_edges(self):
        graph = _make_graph()
        f1 = _make_finding("F-P1", "src/a.py", owner="@a", method="CODEOWNERS")
        f2 = _make_finding("F-P2", "src/b.py", owner="@b", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([f1, f2])
        assert graph.graph.has_edge("team:@a", GraphIdResolver.format_file_id("src/a.py"))
        assert graph.graph.has_edge("team:@b", GraphIdResolver.format_file_id("src/b.py"))
        assert not graph.graph.has_edge("team:@a", GraphIdResolver.format_file_id("src/b.py"))

    def test_three_owners_three_nodes(self):
        graph = _make_graph()
        findings = [
            _make_finding("F-Q1", owner="@a", method="CODEOWNERS"),
            _make_finding("F-Q2", owner="@b", method="Service Metadata"),
            _make_finding("F-Q3", owner="Bob", method="Git History"),
        ]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.total_nodes == 3

    def test_unknown_owner_gets_team_node(self):
        graph = _make_graph()
        finding = _make_finding("F-R1", owner="Unknown", method="Fallback")
        graph.add_node(finding.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([finding])
        assert "team:Unknown" in result.team_node_ids


# ══════════════════════════════════════════════════════════════════════════════
# 9. Missing location — no RESPONSIBLE_FOR edge
# ══════════════════════════════════════════════════════════════════════════════

class TestMissingLocation:
    def test_no_responsible_for_when_no_location(self):
        graph = _make_graph()
        f = _make_finding(owner="@team", method="CODEOWNERS")
        f.location = None  # type: ignore[assignment]
        graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([f])
        assert result.responsible_for_edge_count == 0

    def test_owns_edge_still_created_without_location(self):
        graph = _make_graph()
        f = _make_finding(owner="@team", method="CODEOWNERS")
        f.location = None  # type: ignore[assignment]
        graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([f])
        assert result.owns_edge_count == 1

    def test_no_responsible_for_when_empty_path(self):
        from codecto.core.models import Location
        graph = _make_graph()
        f = _make_finding(owner="@team", method="CODEOWNERS")
        f.location = Location(file_path="", start_line=1, end_line=1)
        graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build([f])
        assert result.responsible_for_edge_count == 0

    def test_no_responsible_for_does_not_raise(self):
        graph = _make_graph()
        f = _make_finding(owner="@team", method="CODEOWNERS")
        f.location = None  # type: ignore[assignment]
        graph.add_node(f.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([f])  # must not raise


# ══════════════════════════════════════════════════════════════════════════════
# 10. Deterministic output
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterministicOutput:
    def test_same_input_same_team_node_ids(self):
        def _run():
            g = _make_graph()
            f = _make_finding(owner="@t", method="CODEOWNERS")
            g.add_node(f.id, NodeType.VULNERABILITY, {})
            return OwnershipGraphBuilder(g).build([f])
        r1 = _run()
        r2 = _run()
        assert r1.team_node_ids == r2.team_node_ids

    def test_same_input_same_owner_node_ids(self):
        def _run():
            g = _make_graph()
            f = _make_finding(owner="Alice", method="Git History")
            g.add_node(f.id, NodeType.VULNERABILITY, {})
            return OwnershipGraphBuilder(g).build([f])
        r1 = _run()
        r2 = _run()
        assert r1.owner_node_ids == r2.owner_node_ids

    def test_team_node_ids_sorted(self):
        graph = _make_graph()
        findings = [
            _make_finding("F-Z1", owner="@z", method="CODEOWNERS"),
            _make_finding("F-Z2", owner="@a", method="CODEOWNERS"),
        ]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.team_node_ids == tuple(sorted(result.team_node_ids))

    def test_owner_node_ids_sorted(self):
        graph = _make_graph()
        findings = [
            _make_finding("F-X1", owner="Zara", method="Git History"),
            _make_finding("F-X2", owner="Aaron", method="Git Blame"),
        ]
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        assert result.owner_node_ids == tuple(sorted(result.owner_node_ids))

    # ── D1.1 order-invariance: different finding order → same result ──────────

    def _make_multi_findings(self) -> list:
        """Three findings: two teams, one individual."""
        return [
            _make_finding("F-ORD1", "src/a.py", owner="@auth",  method="CODEOWNERS"),
            _make_finding("F-ORD2", "src/b.py", owner="@api",   method="Service Metadata"),
            _make_finding("F-ORD3", "src/c.py", owner="Charlie", method="Git History"),
        ]

    def _build_with_order(self, findings: list) -> tuple[KnowledgeGraph, "OwnershipBuildResult"]:
        graph = _make_graph()
        for f in findings:
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        result = OwnershipGraphBuilder(graph).build(findings)
        return graph, result

    def test_reversed_order_same_team_node_ids(self):
        findings = self._make_multi_findings()
        _, r_fwd = self._build_with_order(findings)
        _, r_rev = self._build_with_order(list(reversed(findings)))
        assert r_fwd.team_node_ids == r_rev.team_node_ids

    def test_reversed_order_same_owner_node_ids(self):
        findings = self._make_multi_findings()
        _, r_fwd = self._build_with_order(findings)
        _, r_rev = self._build_with_order(list(reversed(findings)))
        assert r_fwd.owner_node_ids == r_rev.owner_node_ids

    def test_reversed_order_same_edge_counts(self):
        findings = self._make_multi_findings()
        _, r_fwd = self._build_with_order(findings)
        _, r_rev = self._build_with_order(list(reversed(findings)))
        assert r_fwd.owns_edge_count == r_rev.owns_edge_count
        assert r_fwd.responsible_for_edge_count == r_rev.responsible_for_edge_count

    def test_reversed_order_same_nodes_in_graph(self):
        findings = self._make_multi_findings()
        g_fwd, _ = self._build_with_order(findings)
        g_rev, _ = self._build_with_order(list(reversed(findings)))
        # same owner nodes present regardless of order
        owner_nodes_fwd = {n for n in g_fwd.graph if n.startswith(("team:", "owner:"))}
        owner_nodes_rev = {n for n in g_rev.graph if n.startswith(("team:", "owner:"))}
        assert owner_nodes_fwd == owner_nodes_rev

    def test_reversed_order_same_edge_existence(self):
        findings = self._make_multi_findings()
        g_fwd, _ = self._build_with_order(findings)
        g_rev, _ = self._build_with_order(list(reversed(findings)))
        edges_fwd = {(u, v, d["type"]) for u, v, d in g_fwd.graph.edges(data=True)}
        edges_rev = {(u, v, d["type"]) for u, v, d in g_rev.graph.edges(data=True)}
        assert edges_fwd == edges_rev

    def test_all_permutations_same_result(self):
        """Six permutations of three findings must all produce the same result."""
        from itertools import permutations
        findings = self._make_multi_findings()
        results = []
        for perm in permutations(findings):
            _, r = self._build_with_order(list(perm))
            results.append(r)
        # All OwnershipBuildResult values must be identical
        assert all(r.team_node_ids  == results[0].team_node_ids  for r in results)
        assert all(r.owner_node_ids == results[0].owner_node_ids for r in results)
        assert all(r.owns_edge_count == results[0].owns_edge_count for r in results)
        assert all(r.responsible_for_edge_count == results[0].responsible_for_edge_count
                   for r in results)


# ══════════════════════════════════════════════════════════════════════════════
# 11. findings_for_owner() query helper
# ══════════════════════════════════════════════════════════════════════════════

class TestFindingsForOwner:
    def _make_graph_with_owner(
        self,
        owner_id: str,
        finding_ids: list[str],
        node_type: NodeType = NodeType.TEAM,
    ) -> KnowledgeGraph:
        graph = _make_graph()
        graph.add_node(owner_id, node_type, {"name": "owner"})
        for fid in finding_ids:
            graph.add_node(fid, NodeType.VULNERABILITY, {})
            graph.add_edge(owner_id, fid, EdgeType.OWNS, {})
        return graph

    def test_returns_all_owned_findings(self):
        graph = self._make_graph_with_owner("team:@t", ["F-1", "F-2", "F-3"])
        result = findings_for_owner(graph, "team:@t")
        assert sorted(result) == ["F-1", "F-2", "F-3"]

    def test_empty_when_owner_not_in_graph(self):
        graph = _make_graph()
        assert findings_for_owner(graph, "team:@nobody") == []

    def test_empty_when_no_owns_edges(self):
        graph = _make_graph()
        graph.add_node("team:@t", NodeType.TEAM, {})
        assert findings_for_owner(graph, "team:@t") == []

    def test_ignores_non_finding_nodes_on_owns_edge(self):
        graph = _make_graph()
        graph.add_node("team:@t", NodeType.TEAM, {})
        graph.add_node("file:src/a.py", NodeType.FILE, {})
        # OWNS edge to a FILE (unusual but defensive test)
        graph.add_edge("team:@t", "file:src/a.py", EdgeType.OWNS, {})
        result = findings_for_owner(graph, "team:@t")
        assert result == []

    def test_ignores_responsible_for_edges(self):
        graph = _make_graph()
        graph.add_node("team:@t", NodeType.TEAM, {})
        graph.add_node("F-1", NodeType.VULNERABILITY, {})
        graph.add_node("file:a.py", NodeType.FILE, {})
        graph.add_edge("team:@t", "file:a.py", EdgeType.RESPONSIBLE_FOR, {})
        graph.add_edge("team:@t", "F-1", EdgeType.OWNS, {})
        result = findings_for_owner(graph, "team:@t")
        assert result == ["F-1"]

    def test_returns_sorted_list(self):
        graph = self._make_graph_with_owner("team:@t", ["F-3", "F-1", "F-2"])
        result = findings_for_owner(graph, "team:@t")
        assert result == ["F-1", "F-2", "F-3"]

    def test_works_with_owner_nodes(self):
        graph = self._make_graph_with_owner(
            "owner:Alice", ["F-A1"], node_type=NodeType.OWNER
        )
        result = findings_for_owner(graph, "owner:Alice")
        assert result == ["F-A1"]

    def test_integration_with_builder(self):
        graph = _make_graph()
        f1 = _make_finding("F-I1", owner="@team", method="CODEOWNERS")
        f2 = _make_finding("F-I2", owner="@team", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([f1, f2])
        result = findings_for_owner(graph, "team:@team")
        assert sorted(result) == ["F-I1", "F-I2"]


# ══════════════════════════════════════════════════════════════════════════════
# 12. files_for_owner() query helper
# ══════════════════════════════════════════════════════════════════════════════

class TestFilesForOwner:
    def _make_graph_with_owner(
        self,
        owner_id: str,
        file_ids: list[str],
        node_type: NodeType = NodeType.TEAM,
    ) -> KnowledgeGraph:
        graph = _make_graph()
        graph.add_node(owner_id, node_type, {"name": "owner"})
        for fid in file_ids:
            graph.add_node(fid, NodeType.FILE, {})
            graph.add_edge(owner_id, fid, EdgeType.RESPONSIBLE_FOR, {})
        return graph

    def test_returns_all_owned_files(self):
        graph = self._make_graph_with_owner(
            "team:@t", ["file:a.py", "file:b.py"]
        )
        result = files_for_owner(graph, "team:@t")
        assert sorted(result) == ["file:a.py", "file:b.py"]

    def test_empty_when_owner_not_in_graph(self):
        graph = _make_graph()
        assert files_for_owner(graph, "team:@nobody") == []

    def test_empty_when_no_responsible_for_edges(self):
        graph = _make_graph()
        graph.add_node("team:@t", NodeType.TEAM, {})
        assert files_for_owner(graph, "team:@t") == []

    def test_ignores_owns_edges(self):
        graph = _make_graph()
        graph.add_node("team:@t", NodeType.TEAM, {})
        graph.add_node("F-1", NodeType.VULNERABILITY, {})
        graph.add_node("file:a.py", NodeType.FILE, {})
        graph.add_edge("team:@t", "F-1", EdgeType.OWNS, {})
        graph.add_edge("team:@t", "file:a.py", EdgeType.RESPONSIBLE_FOR, {})
        result = files_for_owner(graph, "team:@t")
        assert result == ["file:a.py"]

    def test_ignores_non_file_nodes_on_responsible_for(self):
        graph = _make_graph()
        graph.add_node("team:@t", NodeType.TEAM, {})
        graph.add_node("dep:requests", NodeType.DEPENDENCY, {})
        graph.add_edge("team:@t", "dep:requests", EdgeType.RESPONSIBLE_FOR, {})
        result = files_for_owner(graph, "team:@t")
        assert result == []

    def test_returns_sorted_list(self):
        graph = self._make_graph_with_owner(
            "team:@t", ["file:z.py", "file:a.py", "file:m.py"]
        )
        result = files_for_owner(graph, "team:@t")
        assert result == ["file:a.py", "file:m.py", "file:z.py"]

    def test_works_with_owner_nodes(self):
        graph = self._make_graph_with_owner(
            "owner:Alice", ["file:src/login.py"], node_type=NodeType.OWNER
        )
        result = files_for_owner(graph, "owner:Alice")
        assert result == ["file:src/login.py"]

    def test_integration_with_builder(self):
        graph = _make_graph()
        f1 = _make_finding("F-J1", "src/a.py", owner="@team", method="CODEOWNERS")
        f2 = _make_finding("F-J2", "src/b.py", owner="@team", method="CODEOWNERS")
        for f in (f1, f2):
            graph.add_node(f.id, NodeType.VULNERABILITY, {})
        OwnershipGraphBuilder(graph).build([f1, f2])
        result = files_for_owner(graph, "team:@team")
        expected = sorted([
            GraphIdResolver.format_file_id("src/a.py"),
            GraphIdResolver.format_file_id("src/b.py"),
        ])
        assert result == expected


# ══════════════════════════════════════════════════════════════════════════════
# 13. EdgeType.RESPONSIBLE_FOR constant
# ══════════════════════════════════════════════════════════════════════════════

class TestEdgeTypeConstant:
    def test_responsible_for_exists(self):
        assert hasattr(EdgeType, "RESPONSIBLE_FOR")

    def test_responsible_for_value(self):
        assert EdgeType.RESPONSIBLE_FOR == "RESPONSIBLE_FOR"

    def test_responsible_for_is_str_enum(self):
        assert isinstance(EdgeType.RESPONSIBLE_FOR, str)

    def test_responsible_for_distinct_from_owns(self):
        assert EdgeType.RESPONSIBLE_FOR != EdgeType.OWNS


# ══════════════════════════════════════════════════════════════════════════════
# 14. format_owner_id ID builder
# ══════════════════════════════════════════════════════════════════════════════

class TestFormatOwnerId:
    def test_format_owner_id_scheme(self):
        assert GraphIdResolver.format_owner_id("Alice") == "owner:Alice"

    def test_format_owner_id_with_spaces(self):
        assert GraphIdResolver.format_owner_id("Bob Smith") == "owner:Bob Smith"

    def test_format_owner_id_distinct_from_team_id(self):
        assert GraphIdResolver.format_owner_id("Alice") != GraphIdResolver.format_team_id("Alice")

    def test_format_owner_id_is_static(self):
        assert GraphIdResolver.format_owner_id("X") == "owner:X"
