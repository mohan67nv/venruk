"""
Phase D2 — Risk Attribution Graph Foundation tests.

Coverage plan
─────────────
1.  RiskRecord model — fields, serialization, provenance             — 10 tests
2.  OwnerRiskSummary — fields, to_legacy_dict(), to_dict()           —  8 tests
3.  RiskAttributionReport — to_legacy_dict(), to_dict(), round-trip  —  8 tests
4.  calculate_risk() backward compatibility (legacy API untouched)   —  8 tests
5.  calculate_risk_report() — no reachability input                  —  8 tests
6.  calculate_risk_report() — reachable finding                      —  8 tests
7.  calculate_risk_report() — unreachable finding                    —  6 tests
8.  calculate_risk_report() — unknown finding                        —  4 tests
9.  calculate_risk_report() — attack paths enrichment                —  6 tests
10. TEAM vs OWNER node ID assignment                                  —  6 tests
11. Graph update (update_graph=True) — RISK_ATTRIBUTED_TO edges       —  8 tests
12. Query helper: risk_for_owner()                                    —  6 tests
13. Query helper: findings_by_risk()                                  —  8 tests
14. Query helper: attack_paths_by_risk()                              —  6 tests
15. Determinism — same input, different finding order                 —  6 tests
16. EdgeType.RISK_ATTRIBUTED_TO constant                              —  3 tests
"""

from __future__ import annotations

from dataclasses import replace
from unittest.mock import MagicMock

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
from codecto.intelligence.reachability_models import (
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityReport,
    ReachabilityStatus,
)
from codecto.intelligence.risk_attribution import RiskAttributionEngine
from codecto.intelligence.risk_attribution_models import (
    NOT_ANALYZED,
    OwnerRiskSummary,
    RiskAttributionReport,
    RiskRecord,
    attack_paths_by_risk,
    findings_by_risk,
    risk_for_owner,
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _finding(
    fid: str = "F-001",
    severity: Severity = Severity.HIGH,
    owner: str = "@team",
    method: str = "CODEOWNERS",
    file_path: str = "src/app.py",
    line: int = 10,
) -> Finding:
    f = Finding(
        id=fid,
        title=f"Finding {fid}",
        description="desc",
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id="SEC-001",
        scanner="test",
    )
    f.owner = owner
    f.metadata["ownership_resolution_method"] = method
    return f


def _graph(*finding_ids: str) -> KnowledgeGraph:
    g = KnowledgeGraph()
    for fid in finding_ids:
        g.add_node(fid, NodeType.VULNERABILITY, {})
    return g


def _reach_report(
    finding_id: str,
    status: ReachabilityStatus = ReachabilityStatus.REACHABLE,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
) -> ReachabilityReport:
    meta = ReachabilityMeta(
        finding_id=finding_id,
        status=status,
        confidence=confidence,
    )
    return ReachabilityReport(finding_meta={finding_id: meta})


def _multi_reach_report(
    entries: list[tuple[str, ReachabilityStatus, ReachabilityConfidence]],
) -> ReachabilityReport:
    meta = {
        fid: ReachabilityMeta(finding_id=fid, status=s, confidence=c)
        for fid, s, c in entries
    }
    return ReachabilityReport(finding_meta=meta)


def _mock_attack_path(finding_id: str, path_id: str, confidence_str: str = "HIGH"):
    ap = MagicMock()
    ap.finding_id = finding_id
    ap.id = path_id
    conf = MagicMock()
    conf.value = confidence_str
    ap.confidence = conf
    return ap


# ══════════════════════════════════════════════════════════════════════════════
# 1. RiskRecord model
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskRecord:
    def _make(self) -> RiskRecord:
        return RiskRecord(
            finding_id="F-001",
            owner="@team",
            owner_node_id="team:@team",
            severity="high",
            severity_weight=8.0,
            reachability_status="reachable",
            reachability_confidence="HIGH",
            attack_path_ids=("path-abc",),
        )

    def test_finding_id_stored(self):
        assert self._make().finding_id == "F-001"

    def test_owner_stored(self):
        assert self._make().owner == "@team"

    def test_owner_node_id_stored(self):
        assert self._make().owner_node_id == "team:@team"

    def test_severity_stored(self):
        assert self._make().severity == "high"

    def test_severity_weight_stored(self):
        assert self._make().severity_weight == 8.0

    def test_reachability_status_stored(self):
        assert self._make().reachability_status == "reachable"

    def test_reachability_confidence_stored(self):
        assert self._make().reachability_confidence == "HIGH"

    def test_attack_path_ids_stored(self):
        assert self._make().attack_path_ids == ("path-abc",)

    def test_to_dict_round_trip(self):
        r = self._make()
        assert RiskRecord.from_dict(r.to_dict()) == r

    def test_evidence_optional(self):
        r = RiskRecord(
            finding_id="F-X",
            owner="@t",
            owner_node_id="team:@t",
            severity="low",
            severity_weight=1.0,
            reachability_status=NOT_ANALYZED,
            reachability_confidence="N/A",
        )
        assert r.evidence is None


# ══════════════════════════════════════════════════════════════════════════════
# 2. OwnerRiskSummary
# ══════════════════════════════════════════════════════════════════════════════

class TestOwnerRiskSummary:
    def _make(self) -> OwnerRiskSummary:
        return OwnerRiskSummary(
            owner="@team",
            owner_node_id="team:@team",
            critical=1,
            high=2,
            medium=0,
            low=0,
            info=0,
            total_findings=3,
            risk_score=31.0,
            blast_radius_services=5,
            reachable_findings=2,
            unreachable_findings=0,
            unknown_findings=1,
            not_analyzed_findings=0,
            attack_path_count=2,
        )

    def test_legacy_dict_keys(self):
        d = self._make().to_legacy_dict()
        assert set(d.keys()) == {
            "critical", "high", "medium", "low", "info",
            "total_findings", "risk_score", "blast_radius_services",
        }

    def test_legacy_dict_values(self):
        d = self._make().to_legacy_dict()
        assert d["critical"] == 1
        assert d["high"] == 2
        assert d["total_findings"] == 3
        assert d["risk_score"] == 31.0

    def test_legacy_dict_no_d2_keys(self):
        d = self._make().to_legacy_dict()
        assert "reachable_findings" not in d
        assert "attack_path_count" not in d

    def test_full_dict_has_reachability(self):
        d = self._make().to_dict()
        assert "reachable_findings" in d
        assert d["reachable_findings"] == 2

    def test_full_dict_round_trip(self):
        s = self._make()
        assert OwnerRiskSummary.from_dict(s.to_dict()) == s

    def test_defaults_are_zero(self):
        s = OwnerRiskSummary(owner="X", owner_node_id="team:X")
        assert s.total_findings == 0
        assert s.risk_score == 0.0

    def test_is_frozen(self):
        s = self._make()
        with pytest.raises((AttributeError, TypeError)):
            s.risk_score = 99.0  # type: ignore[misc]

    def test_evidence_optional(self):
        s = OwnerRiskSummary(owner="X", owner_node_id="team:X")
        assert s.evidence is None


# ══════════════════════════════════════════════════════════════════════════════
# 3. RiskAttributionReport
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskAttributionReport:
    def _make(self) -> RiskAttributionReport:
        summary = OwnerRiskSummary(
            owner="@team", owner_node_id="team:@team",
            high=1, total_findings=1, risk_score=8.0,
        )
        record = RiskRecord(
            finding_id="F-001",
            owner="@team", owner_node_id="team:@team",
            severity="high", severity_weight=8.0,
            reachability_status="reachable",
            reachability_confidence="HIGH",
        )
        return RiskAttributionReport(
            owner_summaries={"@team": summary},
            records=(record,),
        )

    def test_to_legacy_dict_format(self):
        d = self._make().to_legacy_dict()
        assert "@team" in d
        assert set(d["@team"].keys()) == {
            "critical", "high", "medium", "low", "info",
            "total_findings", "risk_score", "blast_radius_services",
        }

    def test_to_legacy_dict_values(self):
        d = self._make().to_legacy_dict()
        assert d["@team"]["high"] == 1
        assert d["@team"]["risk_score"] == 8.0

    def test_to_dict_has_records(self):
        d = self._make().to_dict()
        assert "records" in d
        assert len(d["records"]) == 1

    def test_to_dict_has_owner_summaries(self):
        d = self._make().to_dict()
        assert "owner_summaries" in d
        assert "@team" in d["owner_summaries"]

    def test_analysis_version(self):
        assert self._make().analysis_version == "risk_attribution.v2"

    def test_round_trip(self):
        r = self._make()
        assert RiskAttributionReport.from_dict(r.to_dict()) == r

    def test_empty_report(self):
        r = RiskAttributionReport()
        assert r.to_legacy_dict() == {}
        assert r.records == ()

    def test_is_frozen(self):
        r = self._make()
        with pytest.raises((AttributeError, TypeError)):
            r.analysis_version = "x"  # type: ignore[misc]


# ══════════════════════════════════════════════════════════════════════════════
# 4. calculate_risk() backward compatibility (legacy API untouched)
# ══════════════════════════════════════════════════════════════════════════════

class TestLegacyCalculateRisk:
    """The legacy API must be BYTE-FOR-BYTE compatible with pre-D2 output."""

    def test_returns_dict(self):
        g = _graph("F-001")
        f = _finding("F-001")
        result = RiskAttributionEngine(g).calculate_risk([f])
        assert isinstance(result, dict)

    def test_owner_key_in_result(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="@team")
        result = RiskAttributionEngine(g).calculate_risk([f])
        assert "@team" in result

    def test_severity_counted(self):
        g = _graph("F-001")
        f = _finding("F-001", severity=Severity.CRITICAL)
        result = RiskAttributionEngine(g).calculate_risk([f])
        assert result["@team"]["critical"] == 1

    def test_risk_score_accumulated(self):
        g = _graph("F-001")
        f = _finding("F-001", severity=Severity.CRITICAL)
        result = RiskAttributionEngine(g).calculate_risk([f])
        assert result["@team"]["risk_score"] == Severity.CRITICAL.weight

    def test_unknown_owner_fallback(self):
        g = _graph("F-001")
        f = _finding("F-001")
        f.owner = None
        result = RiskAttributionEngine(g).calculate_risk([f])
        assert "Unknown" in result

    def test_legacy_keys_unchanged(self):
        g = _graph("F-001")
        f = _finding("F-001")
        result = RiskAttributionEngine(g).calculate_risk([f])
        assert set(result["@team"].keys()) == {
            "critical", "high", "medium", "low", "info",
            "total_findings", "risk_score", "blast_radius_services",
        }

    def test_multiple_findings_same_owner(self):
        g = _graph("F-001", "F-002")
        findings = [
            _finding("F-001", severity=Severity.HIGH),
            _finding("F-002", severity=Severity.MEDIUM),
        ]
        result = RiskAttributionEngine(g).calculate_risk(findings)
        assert result["@team"]["total_findings"] == 2

    def test_empty_findings_returns_empty_dict(self):
        g = _graph()
        result = RiskAttributionEngine(g).calculate_risk([])
        assert result == {}


# ══════════════════════════════════════════════════════════════════════════════
# 5. calculate_risk_report() — no reachability input
# ══════════════════════════════════════════════════════════════════════════════

class TestCalculateRiskReportNoReachability:
    def test_returns_risk_attribution_report(self):
        g = _graph("F-001")
        f = _finding("F-001")
        result = RiskAttributionEngine(g).calculate_risk_report([f])
        assert isinstance(result, RiskAttributionReport)

    def test_owner_in_summaries(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="@team")
        result = RiskAttributionEngine(g).calculate_risk_report([f])
        assert "@team" in result.owner_summaries

    def test_severity_counted_in_summary(self):
        g = _graph("F-001")
        f = _finding("F-001", severity=Severity.HIGH)
        result = RiskAttributionEngine(g).calculate_risk_report([f])
        assert result.owner_summaries["@team"].high == 1

    def test_record_created(self):
        g = _graph("F-001")
        f = _finding("F-001")
        result = RiskAttributionEngine(g).calculate_risk_report([f])
        assert len(result.records) == 1

    def test_record_reachability_not_analyzed(self):
        g = _graph("F-001")
        f = _finding("F-001")
        result = RiskAttributionEngine(g).calculate_risk_report([f])
        assert result.records[0].reachability_status == NOT_ANALYZED

    def test_record_confidence_na(self):
        g = _graph("F-001")
        f = _finding("F-001")
        result = RiskAttributionEngine(g).calculate_risk_report([f])
        assert result.records[0].reachability_confidence == "N/A"

    def test_to_legacy_dict_matches_calculate_risk(self):
        g = _graph("F-001")
        f = _finding("F-001", severity=Severity.HIGH)
        engine = RiskAttributionEngine(g)
        legacy = engine.calculate_risk([f])
        report = engine.calculate_risk_report([f])
        assert report.to_legacy_dict() == legacy

    def test_empty_findings_empty_report(self):
        g = _graph()
        result = RiskAttributionEngine(g).calculate_risk_report([])
        assert result.owner_summaries == {}
        assert result.records == ()


# ══════════════════════════════════════════════════════════════════════════════
# 6. calculate_risk_report() — reachable finding
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskReportReachable:
    def _run(self):
        g = _graph("F-001")
        f = _finding("F-001", severity=Severity.CRITICAL)
        reach = _reach_report("F-001", ReachabilityStatus.REACHABLE, ReachabilityConfidence.HIGH)
        report = RiskAttributionEngine(g).calculate_risk_report([f], reach)
        return report, f

    def test_record_status_reachable(self):
        report, _ = self._run()
        assert report.records[0].reachability_status == "reachable"

    def test_record_confidence_high(self):
        report, _ = self._run()
        assert report.records[0].reachability_confidence == "HIGH"

    def test_summary_reachable_findings_count(self):
        report, _ = self._run()
        assert report.owner_summaries["@team"].reachable_findings == 1

    def test_summary_unreachable_is_zero(self):
        report, _ = self._run()
        assert report.owner_summaries["@team"].unreachable_findings == 0

    def test_record_has_evidence(self):
        report, _ = self._run()
        assert report.records[0].evidence is not None

    def test_evidence_has_reachability_verdict_ref(self):
        report, _ = self._run()
        evidence = report.records[0].evidence
        refs = evidence.ref_ids(EvidenceKind.REACHABILITY_VERDICT)
        assert "F-001" in refs

    def test_evidence_has_finding_ref(self):
        report, _ = self._run()
        evidence = report.records[0].evidence
        refs = evidence.ref_ids(EvidenceKind.FINDING)
        assert "F-001" in refs

    def test_legacy_dict_still_has_correct_severity(self):
        report, _ = self._run()
        assert report.to_legacy_dict()["@team"]["critical"] == 1


# ══════════════════════════════════════════════════════════════════════════════
# 7. calculate_risk_report() — unreachable finding
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskReportUnreachable:
    def _run(self):
        g = _graph("F-001")
        f = _finding("F-001", severity=Severity.HIGH)
        reach = _reach_report("F-001", ReachabilityStatus.UNREACHABLE, ReachabilityConfidence.HIGH)
        return RiskAttributionEngine(g).calculate_risk_report([f], reach)

    def test_record_status_unreachable(self):
        assert self._run().records[0].reachability_status == "unreachable"

    def test_summary_unreachable_count(self):
        assert self._run().owner_summaries["@team"].unreachable_findings == 1

    def test_summary_reachable_is_zero(self):
        assert self._run().owner_summaries["@team"].reachable_findings == 0

    def test_risk_score_unchanged(self):
        report = self._run()
        assert report.owner_summaries["@team"].risk_score == Severity.HIGH.weight

    def test_to_legacy_dict_severity_present(self):
        assert self._run().to_legacy_dict()["@team"]["high"] == 1

    def test_evidence_has_reachability_ref(self):
        report = self._run()
        refs = report.records[0].evidence.ref_ids(EvidenceKind.REACHABILITY_VERDICT)
        assert "F-001" in refs


# ══════════════════════════════════════════════════════════════════════════════
# 8. calculate_risk_report() — unknown reachability
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskReportUnknown:
    def _run(self):
        g = _graph("F-001")
        f = _finding("F-001")
        reach = _reach_report("F-001", ReachabilityStatus.UNKNOWN, ReachabilityConfidence.LOW)
        return RiskAttributionEngine(g).calculate_risk_report([f], reach)

    def test_record_status_unknown(self):
        assert self._run().records[0].reachability_status == "unknown"

    def test_summary_unknown_count(self):
        assert self._run().owner_summaries["@team"].unknown_findings == 1

    def test_not_analyzed_is_zero(self):
        assert self._run().owner_summaries["@team"].not_analyzed_findings == 0

    def test_confidence_low(self):
        assert self._run().records[0].reachability_confidence == "LOW"


# ══════════════════════════════════════════════════════════════════════════════
# 9. Attack path enrichment
# ══════════════════════════════════════════════════════════════════════════════

class TestAttackPathEnrichment:
    def _run(self):
        g = _graph("F-001")
        f = _finding("F-001")
        reach = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        ap = _mock_attack_path("F-001", "path-abc123")
        return RiskAttributionEngine(g).calculate_risk_report([f], reach, [ap])

    def test_attack_path_ids_in_record(self):
        assert "path-abc123" in self._run().records[0].attack_path_ids

    def test_attack_path_count_in_summary(self):
        assert self._run().owner_summaries["@team"].attack_path_count == 1

    def test_multiple_paths_same_finding(self):
        g = _graph("F-001")
        f = _finding("F-001")
        reach = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        ap1 = _mock_attack_path("F-001", "path-1")
        ap2 = _mock_attack_path("F-001", "path-2")
        report = RiskAttributionEngine(g).calculate_risk_report([f], reach, [ap1, ap2])
        assert report.owner_summaries["@team"].attack_path_count == 2

    def test_no_paths_attack_path_ids_empty(self):
        g = _graph("F-001")
        f = _finding("F-001")
        report = RiskAttributionEngine(g).calculate_risk_report([f])
        assert report.records[0].attack_path_ids == ()

    def test_path_not_for_this_finding_ignored(self):
        g = _graph("F-001")
        f = _finding("F-001")
        ap = _mock_attack_path("F-999", "path-xyz")
        report = RiskAttributionEngine(g).calculate_risk_report([f], None, [ap])
        assert report.records[0].attack_path_ids == ()

    def test_attack_path_ids_sorted(self):
        g = _graph("F-001")
        f = _finding("F-001")
        reach = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        ap1 = _mock_attack_path("F-001", "path-z")
        ap2 = _mock_attack_path("F-001", "path-a")
        report = RiskAttributionEngine(g).calculate_risk_report([f], reach, [ap1, ap2])
        ids = report.records[0].attack_path_ids
        assert ids == tuple(sorted(ids))


# ══════════════════════════════════════════════════════════════════════════════
# 10. TEAM vs OWNER node ID assignment
# ══════════════════════════════════════════════════════════════════════════════

class TestTeamVsOwnerNodeId:
    def test_codeowners_method_yields_team_node_id(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="@sec", method="CODEOWNERS")
        report = RiskAttributionEngine(g).calculate_risk_report([f])
        assert report.records[0].owner_node_id == "team:@sec"

    def test_service_metadata_method_yields_team_node_id(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="svc-team", method="Service Metadata")
        report = RiskAttributionEngine(g).calculate_risk_report([f])
        assert report.records[0].owner_node_id == "team:svc-team"

    def test_fallback_method_yields_team_unknown(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="Unknown", method="Fallback")
        report = RiskAttributionEngine(g).calculate_risk_report([f])
        assert report.records[0].owner_node_id == "team:Unknown"

    def test_git_history_method_yields_owner_node_id(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="Alice Smith", method="Git History")
        report = RiskAttributionEngine(g).calculate_risk_report([f])
        assert report.records[0].owner_node_id == "owner:Alice Smith"

    def test_git_blame_method_yields_owner_node_id(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="Bob Jones", method="Git Blame")
        report = RiskAttributionEngine(g).calculate_risk_report([f])
        assert report.records[0].owner_node_id == "owner:Bob Jones"

    def test_summary_owner_node_id_consistent_with_record(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="@api", method="CODEOWNERS")
        report = RiskAttributionEngine(g).calculate_risk_report([f])
        assert report.owner_summaries["@api"].owner_node_id == "team:@api"


# ══════════════════════════════════════════════════════════════════════════════
# 11. Graph update (update_graph=True) — RISK_ATTRIBUTED_TO edges
# ══════════════════════════════════════════════════════════════════════════════

class TestGraphUpdate:
    def _setup(self, owner="@team", method="CODEOWNERS"):
        g = _graph("F-001")
        team_id = GraphIdResolver.format_team_id(owner)
        g.add_node(team_id, NodeType.TEAM, {"name": owner})
        f = _finding("F-001", severity=Severity.HIGH, owner=owner, method=method)
        reach = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        return g, f, reach, team_id

    def test_risk_attributed_to_edge_created(self):
        g, f, reach, team_id = self._setup()
        RiskAttributionEngine(g).calculate_risk_report(
            [f], reach, update_graph=True
        )
        assert g.graph.has_edge("F-001", team_id)

    def test_risk_attributed_to_edge_type(self):
        g, f, reach, team_id = self._setup()
        RiskAttributionEngine(g).calculate_risk_report(
            [f], reach, update_graph=True
        )
        edata = g.graph.edges["F-001", team_id]
        assert edata["type"] == EdgeType.RISK_ATTRIBUTED_TO

    def test_edge_carries_reachability_status(self):
        g, f, reach, team_id = self._setup()
        RiskAttributionEngine(g).calculate_risk_report(
            [f], reach, update_graph=True
        )
        edata = g.graph.edges["F-001", team_id]
        assert edata["reachability_status"] == "reachable"

    def test_edge_carries_risk_score(self):
        g, f, reach, team_id = self._setup()
        RiskAttributionEngine(g).calculate_risk_report(
            [f], reach, update_graph=True
        )
        edata = g.graph.edges["F-001", team_id]
        assert edata["risk_score"] == Severity.HIGH.weight

    def test_team_node_updated_with_risk_score(self):
        g, f, reach, team_id = self._setup()
        RiskAttributionEngine(g).calculate_risk_report(
            [f], reach, update_graph=True
        )
        assert g.graph.nodes[team_id]["risk_score"] == Severity.HIGH.weight

    def test_team_node_updated_with_finding_count(self):
        g, f, reach, team_id = self._setup()
        RiskAttributionEngine(g).calculate_risk_report(
            [f], reach, update_graph=True
        )
        assert g.graph.nodes[team_id]["total_findings"] == 1

    def test_no_graph_update_by_default(self):
        g, f, reach, team_id = self._setup()
        RiskAttributionEngine(g).calculate_risk_report([f], reach)
        assert not g.graph.has_edge("F-001", team_id)

    def test_missing_owner_node_does_not_raise(self):
        g = _graph("F-001")
        f = _finding("F-001", owner="@ghost", method="CODEOWNERS")
        reach = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        # No team node exists — should not raise
        RiskAttributionEngine(g).calculate_risk_report([f], reach, update_graph=True)


# ══════════════════════════════════════════════════════════════════════════════
# 12. risk_for_owner() query helper
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskForOwner:
    def _report(self) -> RiskAttributionReport:
        g = _graph("F-001", "F-002")
        findings = [
            _finding("F-001", owner="@auth", method="CODEOWNERS"),
            _finding("F-002", owner="@api", method="CODEOWNERS"),
        ]
        return RiskAttributionEngine(g).calculate_risk_report(findings)

    def test_returns_summary_for_known_owner(self):
        assert risk_for_owner(self._report(), "@auth") is not None

    def test_returns_none_for_unknown_owner(self):
        assert risk_for_owner(self._report(), "@nobody") is None

    def test_correct_owner_summary_returned(self):
        summary = risk_for_owner(self._report(), "@auth")
        assert summary.owner == "@auth"

    def test_does_not_return_wrong_owner(self):
        summary = risk_for_owner(self._report(), "@auth")
        assert summary is not risk_for_owner(self._report(), "@api")

    def test_empty_report_returns_none(self):
        assert risk_for_owner(RiskAttributionReport(), "@team") is None

    def test_risk_score_accessible(self):
        summary = risk_for_owner(self._report(), "@auth")
        assert summary.risk_score >= 0.0


# ══════════════════════════════════════════════════════════════════════════════
# 13. findings_by_risk() query helper
# ══════════════════════════════════════════════════════════════════════════════

class TestFindingsByRisk:
    def _report(self) -> RiskAttributionReport:
        g = _graph("F-C", "F-H", "F-M", "F-L")
        findings = [
            _finding("F-C", severity=Severity.CRITICAL),
            _finding("F-H", severity=Severity.HIGH),
            _finding("F-M", severity=Severity.MEDIUM),
            _finding("F-L", severity=Severity.LOW),
        ]
        reach = _multi_reach_report([
            ("F-C", ReachabilityStatus.REACHABLE, ReachabilityConfidence.HIGH),
            ("F-H", ReachabilityStatus.UNREACHABLE, ReachabilityConfidence.HIGH),
            ("F-M", ReachabilityStatus.UNKNOWN, ReachabilityConfidence.LOW),
            ("F-L", ReachabilityStatus.REACHABLE, ReachabilityConfidence.MEDIUM),
        ])
        return RiskAttributionEngine(g).calculate_risk_report(findings, reach)

    def test_returns_all_records_by_default(self):
        assert len(findings_by_risk(self._report())) == 4

    def test_sorted_by_severity_descending(self):
        records = findings_by_risk(self._report())
        weights = [r.severity_weight for r in records]
        assert weights == sorted(weights, reverse=True)

    def test_min_score_filters(self):
        records = findings_by_risk(self._report(), min_score=8.0)
        assert all(r.severity_weight >= 8.0 for r in records)

    def test_min_score_critical_only(self):
        records = findings_by_risk(self._report(), min_score=15.0)
        assert len(records) == 1
        assert records[0].finding_id == "F-C"

    def test_reachability_filter_reachable(self):
        records = findings_by_risk(self._report(), reachability_filter="reachable")
        assert all(r.reachability_status == "reachable" for r in records)
        assert len(records) == 2

    def test_reachability_filter_unreachable(self):
        records = findings_by_risk(self._report(), reachability_filter="unreachable")
        assert len(records) == 1
        assert records[0].finding_id == "F-H"

    def test_combined_min_score_and_filter(self):
        records = findings_by_risk(
            self._report(), min_score=3.0, reachability_filter="reachable"
        )
        assert all(r.severity_weight >= 3.0 for r in records)
        assert all(r.reachability_status == "reachable" for r in records)

    def test_empty_result_when_no_match(self):
        assert findings_by_risk(self._report(), min_score=100.0) == []


# ══════════════════════════════════════════════════════════════════════════════
# 14. attack_paths_by_risk() query helper
# ══════════════════════════════════════════════════════════════════════════════

class TestAttackPathsByRisk:
    def _paths(self) -> list:
        return [
            _mock_attack_path("F-1", "path-z", "LOW"),
            _mock_attack_path("F-2", "path-a", "HIGH"),
            _mock_attack_path("F-3", "path-m", "MEDIUM"),
        ]

    def test_returns_list(self):
        assert isinstance(attack_paths_by_risk(self._paths()), list)

    def test_high_confidence_first(self):
        sorted_paths = attack_paths_by_risk(self._paths())
        assert sorted_paths[0].id == "path-a"  # HIGH

    def test_low_confidence_last(self):
        sorted_paths = attack_paths_by_risk(self._paths())
        assert sorted_paths[-1].id == "path-z"  # LOW

    def test_does_not_mutate_input(self):
        paths = self._paths()
        original_order = [p.id for p in paths]
        attack_paths_by_risk(paths)
        assert [p.id for p in paths] == original_order

    def test_empty_list(self):
        assert attack_paths_by_risk([]) == []

    def test_deterministic_tie_breaking(self):
        p1 = _mock_attack_path("F-1", "path-b", "HIGH")
        p2 = _mock_attack_path("F-2", "path-a", "HIGH")
        sorted_paths = attack_paths_by_risk([p1, p2])
        assert sorted_paths[0].id == "path-a"  # lexicographically smaller ID first


# ══════════════════════════════════════════════════════════════════════════════
# 15. Determinism
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminism:
    def _make_findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.HIGH, owner="@api"),
            _finding("F-C", severity=Severity.MEDIUM, owner="@auth"),
        ]

    def _build(self, findings):
        g = _graph(*[f.id for f in findings])
        reach = _multi_reach_report([
            (f.id, ReachabilityStatus.REACHABLE, ReachabilityConfidence.HIGH)
            for f in findings
        ])
        return RiskAttributionEngine(g).calculate_risk_report(findings, reach)

    def test_same_order_same_records(self):
        findings = self._make_findings()
        r1 = self._build(findings)
        r2 = self._build(findings)
        assert r1.records == r2.records

    def test_reversed_order_same_records(self):
        findings = self._make_findings()
        r1 = self._build(findings)
        r2 = self._build(list(reversed(findings)))
        assert r1.records == r2.records

    def test_records_sorted_by_weight_descending(self):
        report = self._build(self._make_findings())
        weights = [r.severity_weight for r in report.records]
        assert weights == sorted(weights, reverse=True)

    def test_reversed_order_same_owner_summaries(self):
        findings = self._make_findings()
        r1 = self._build(findings)
        r2 = self._build(list(reversed(findings)))
        assert r1.owner_summaries == r2.owner_summaries

    def test_all_permutations_same_records(self):
        from itertools import permutations
        findings = self._make_findings()
        results = [self._build(list(perm)) for perm in permutations(findings)]
        first = results[0].records
        assert all(r.records == first for r in results)

    def test_to_legacy_dict_deterministic(self):
        findings = self._make_findings()
        r1 = self._build(findings)
        r2 = self._build(list(reversed(findings)))
        assert r1.to_legacy_dict() == r2.to_legacy_dict()


# ══════════════════════════════════════════════════════════════════════════════
# 16. EdgeType.RISK_ATTRIBUTED_TO constant
# ══════════════════════════════════════════════════════════════════════════════

class TestEdgeTypeConstant:
    def test_exists(self):
        assert hasattr(EdgeType, "RISK_ATTRIBUTED_TO")

    def test_value(self):
        assert EdgeType.RISK_ATTRIBUTED_TO == "RISK_ATTRIBUTED_TO"

    def test_distinct_from_owns(self):
        assert EdgeType.RISK_ATTRIBUTED_TO != EdgeType.OWNS
