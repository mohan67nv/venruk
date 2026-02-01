"""
Phase E1 — Copilot Context Engine Foundation tests.

Coverage plan
─────────────
 1.  CopilotQuestion model — fields, serialization, round-trip           — 10 tests
 2.  CopilotContext model — fields, serialization, round-trip             — 10 tests
 3.  CopilotContextSummary — fields, serialization, round-trip            —  8 tests
 4.  build_for_finding() — basic contract                                 — 10 tests
 5.  build_for_finding() — reachability enrichment                        —  8 tests
 6.  build_for_finding() — attack path enrichment                         —  6 tests
 7.  build_for_owner()   — basic contract                                 —  8 tests
 8.  build_for_owner()   — ownership-aware grouping                       —  6 tests
 9.  build_for_attack_path() — contract                                   —  8 tests
10.  build_overview()    — contract                                        —  8 tests
11.  build_overview()    — top_n parameter                                 —  4 tests
12.  summarize()         — finding summary                                 —  6 tests
13.  summarize()         — owner summary                                   —  4 tests
14.  summarize()         — attack path summary                             —  4 tests
15.  summarize()         — overview summary                                —  4 tests
16.  Determinism — build_for_finding different finding order               —  6 tests
17.  Determinism — build_for_owner different finding order                 —  4 tests
18.  Determinism — build_overview different finding order                  —  4 tests
19.  Graceful degradation — no reachability report                         —  6 tests
20.  Graceful degradation — no RiskAttributionReport                       —  4 tests
21.  Graceful degradation — unknown finding_id / owner / path_id          —  6 tests
22.  Questions — generated for each context type                           —  8 tests
23.  CopilotContextType enum                                               —  4 tests
"""

from __future__ import annotations

from itertools import permutations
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
from codecto.intelligence.copilot_context import (
    CopilotContext,
    CopilotContextBuilder,
    CopilotContextSummary,
    CopilotContextType,
    CopilotQuestion,
    _context_id,
    _question_id,
)
from codecto.intelligence.reachability_models import (
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityReport,
    ReachabilityStatus,
)
from codecto.intelligence.risk_attribution_models import (
    OwnerRiskSummary,
    RiskAttributionReport,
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


def _multi_reach(
    entries: list[tuple[str, ReachabilityStatus, ReachabilityConfidence]],
) -> ReachabilityReport:
    return ReachabilityReport(
        finding_meta={
            fid: ReachabilityMeta(finding_id=fid, status=s, confidence=c)
            for fid, s, c in entries
        }
    )


def _mock_attack_path(
    finding_id: str,
    path_id: str,
    confidence_str: str = "HIGH",
    path: list[str] | None = None,
    entrypoint_id: str = "ep-1",
):
    ap = MagicMock()
    ap.finding_id = finding_id
    ap.id = path_id
    ap.entrypoint_id = entrypoint_id
    ap.path = path or ["ep-node", finding_id]
    ap.edges = []
    conf = MagicMock()
    conf.value = confidence_str
    ap.confidence = conf
    ap.path_length = len(ap.path)

    def _to_dict():
        return {
            "id": path_id,
            "finding_id": finding_id,
            "entrypoint_id": entrypoint_id,
            "path": ap.path,
            "edges": [],
            "confidence": confidence_str,
            "path_length": len(ap.path),
            "explanation": "test path",
        }
    ap.to_dict = _to_dict
    return ap


def _risk_report(owner: str, method: str = "CODEOWNERS") -> RiskAttributionReport:
    summary = OwnerRiskSummary(
        owner=owner,
        owner_node_id=f"team:{owner}",
        high=1,
        total_findings=1,
        risk_score=8.0,
        reachable_findings=1,
    )
    return RiskAttributionReport(owner_summaries={owner: summary})


def _builder(
    findings=None,
    rr=None,
    rar=None,
    attack_paths=None,
):
    return CopilotContextBuilder(
        findings=findings or [],
        graph=None,
        reachability_report=rr,
        risk_attribution_report=rar,
        attack_paths=attack_paths,
    )


# ══════════════════════════════════════════════════════════════════════════════
# 1. CopilotQuestion model
# ══════════════════════════════════════════════════════════════════════════════

class TestCopilotQuestion:
    def _make(self) -> CopilotQuestion:
        return CopilotQuestion(
            question_id="qid-abc",
            question="What is the risk?",
            context_type="finding",
            ref_id="F-001",
            priority=1,
        )

    def test_question_id_stored(self):
        assert self._make().question_id == "qid-abc"

    def test_question_stored(self):
        assert self._make().question == "What is the risk?"

    def test_context_type_stored(self):
        assert self._make().context_type == "finding"

    def test_ref_id_stored(self):
        assert self._make().ref_id == "F-001"

    def test_priority_stored(self):
        assert self._make().priority == 1

    def test_evidence_optional(self):
        assert self._make().evidence is None

    def test_to_dict_round_trip(self):
        q = self._make()
        assert CopilotQuestion.from_dict(q.to_dict()) == q

    def test_to_dict_no_evidence_key_when_none(self):
        d = self._make().to_dict()
        assert "evidence" not in d

    def test_is_frozen(self):
        q = self._make()
        with pytest.raises((AttributeError, TypeError)):
            q.priority = 5  # type: ignore[misc]

    def test_with_evidence_round_trips(self):
        evidence = AnalysisEvidence.from_refs([], producer="test")
        q = CopilotQuestion(
            question_id="x", question="y", context_type="overview",
            ref_id="overview", priority=3, evidence=evidence,
        )
        assert CopilotQuestion.from_dict(q.to_dict()) == q


# ══════════════════════════════════════════════════════════════════════════════
# 2. CopilotContext model
# ══════════════════════════════════════════════════════════════════════════════

class TestCopilotContext:
    def _make(self) -> CopilotContext:
        return CopilotContext(
            context_id="ctx-abc",
            context_type="finding",
            query_ref="F-001",
            finding={"id": "F-001", "title": "Test"},
        )

    def test_context_id_stored(self):
        assert self._make().context_id == "ctx-abc"

    def test_context_type_stored(self):
        assert self._make().context_type == "finding"

    def test_query_ref_stored(self):
        assert self._make().query_ref == "F-001"

    def test_default_collections_empty(self):
        ctx = self._make()
        assert ctx.attack_paths == ()
        assert ctx.owned_findings == ()
        assert ctx.questions == ()

    def test_schema_version(self):
        assert "copilot_context" in self._make().schema_version

    def test_to_dict_round_trip(self):
        ctx = self._make()
        assert CopilotContext.from_dict(ctx.to_dict()) == ctx

    def test_is_frozen(self):
        ctx = self._make()
        with pytest.raises((AttributeError, TypeError)):
            ctx.query_ref = "x"  # type: ignore[misc]

    def test_finding_dict_preserved(self):
        ctx = self._make()
        assert ctx.finding["title"] == "Test"

    def test_empty_context_round_trip(self):
        ctx = CopilotContext(context_id="x", context_type="overview", query_ref="overview")
        assert CopilotContext.from_dict(ctx.to_dict()) == ctx

    def test_questions_tuple_in_round_trip(self):
        q = CopilotQuestion(
            question_id="q1", question="?", context_type="finding",
            ref_id="F-001", priority=1,
        )
        ctx = CopilotContext(
            context_id="c1", context_type="finding", query_ref="F-001",
            questions=(q,),
        )
        restored = CopilotContext.from_dict(ctx.to_dict())
        assert len(restored.questions) == 1
        assert restored.questions[0] == q


# ══════════════════════════════════════════════════════════════════════════════
# 3. CopilotContextSummary
# ══════════════════════════════════════════════════════════════════════════════

class TestCopilotContextSummary:
    def _make(self) -> CopilotContextSummary:
        return CopilotContextSummary(
            context_id="ctx-abc",
            context_type="finding",
            query_ref="F-001",
            headline="[HIGH] Test Finding",
            severity="high",
            reachability_status="reachable",
            owner="@team",
            finding_count=1,
            attack_path_count=2,
        )

    def test_headline_stored(self):
        assert self._make().headline == "[HIGH] Test Finding"

    def test_severity_stored(self):
        assert self._make().severity == "high"

    def test_reachability_status_stored(self):
        assert self._make().reachability_status == "reachable"

    def test_owner_stored(self):
        assert self._make().owner == "@team"

    def test_finding_count_stored(self):
        assert self._make().finding_count == 1

    def test_attack_path_count_stored(self):
        assert self._make().attack_path_count == 2

    def test_to_dict_round_trip(self):
        s = self._make()
        assert CopilotContextSummary.from_dict(s.to_dict()) == s

    def test_is_frozen(self):
        s = self._make()
        with pytest.raises((AttributeError, TypeError)):
            s.headline = "x"  # type: ignore[misc]


# ══════════════════════════════════════════════════════════════════════════════
# 4. build_for_finding() — basic contract
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildForFinding:
    def test_returns_copilot_context(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert isinstance(ctx, CopilotContext)

    def test_context_type_is_finding(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.context_type == CopilotContextType.FINDING.value

    def test_query_ref_is_finding_id(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.query_ref == "F-001"

    def test_finding_dict_populated(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.finding is not None
        assert ctx.finding["id"] == "F-001"

    def test_finding_dict_has_severity(self):
        f = _finding("F-001", severity=Severity.CRITICAL)
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.finding["severity"] == "critical"

    def test_finding_dict_has_owner(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.finding["owner"] == "@auth"

    def test_owner_name_populated(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.owner_name == "@auth"

    def test_questions_generated(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert len(ctx.questions) > 0

    def test_evidence_populated(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.evidence is not None
        assert "F-001" in ctx.evidence.ref_ids(EvidenceKind.FINDING)

    def test_context_id_deterministic(self):
        f = _finding("F-001")
        builder = _builder([f])
        ctx1 = builder.build_for_finding("F-001")
        ctx2 = builder.build_for_finding("F-001")
        assert ctx1.context_id == ctx2.context_id


# ══════════════════════════════════════════════════════════════════════════════
# 5. build_for_finding() — reachability enrichment
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildForFindingReachability:
    def test_reachability_populated_when_report_present(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        assert ctx.reachability is not None

    def test_reachability_status_reachable(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        assert ctx.reachability["status"] == "reachable"

    def test_reachability_none_without_report(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.reachability is None

    def test_reachability_none_for_unknown_finding_in_report(self):
        f = _finding("F-001")
        rr = _reach_report("F-999")  # different finding
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        assert ctx.reachability is None

    def test_unreachable_status(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.UNREACHABLE)
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        assert ctx.reachability["status"] == "unreachable"

    def test_reachability_has_finding_id(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.UNKNOWN)
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        assert ctx.reachability["finding_id"] == "F-001"

    def test_reachability_verdict_in_evidence(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        refs = ctx.evidence.ref_ids(EvidenceKind.REACHABILITY_VERDICT)
        assert "F-001" in refs

    def test_unknown_reachability_status(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.UNKNOWN)
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        assert ctx.reachability["status"] == "unknown"


# ══════════════════════════════════════════════════════════════════════════════
# 6. build_for_finding() — attack path enrichment
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildForFindingAttackPaths:
    def test_attack_paths_empty_without_paths(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.attack_paths == ()

    def test_attack_paths_populated(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_finding("F-001")
        assert len(ctx.attack_paths) == 1

    def test_attack_path_dict_has_id(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_finding("F-001")
        assert ctx.attack_paths[0]["id"] == "path-1"

    def test_attack_paths_for_other_findings_excluded(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-999", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_finding("F-001")
        assert ctx.attack_paths == ()

    def test_multiple_attack_paths_sorted_high_first(self):
        f = _finding("F-001")
        ap_h = _mock_attack_path("F-001", "path-z", "HIGH")
        ap_l = _mock_attack_path("F-001", "path-a", "LOW")
        ctx = _builder([f], attack_paths=[ap_l, ap_h]).build_for_finding("F-001")
        # HIGH should come first
        assert ctx.attack_paths[0]["confidence"] == "HIGH"

    def test_attack_path_ids_in_evidence(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-xyz")
        ctx = _builder([f], attack_paths=[ap]).build_for_finding("F-001")
        assert "path-xyz" in ctx.evidence.ref_ids(EvidenceKind.ATTACK_PATH)


# ══════════════════════════════════════════════════════════════════════════════
# 7. build_for_owner() — basic contract
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildForOwner:
    def test_returns_copilot_context(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert isinstance(ctx, CopilotContext)

    def test_context_type_is_owner(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert ctx.context_type == CopilotContextType.OWNER.value

    def test_query_ref_is_owner_name(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert ctx.query_ref == "@auth"

    def test_owner_name_stored(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert ctx.owner_name == "@auth"

    def test_owned_findings_populated(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert len(ctx.owned_findings) == 1

    def test_owned_findings_have_id(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert ctx.owned_findings[0]["id"] == "F-001"

    def test_unknown_owner_empty_findings(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@other")
        assert ctx.owned_findings == ()

    def test_questions_generated(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert len(ctx.questions) > 0


# ══════════════════════════════════════════════════════════════════════════════
# 8. build_for_owner() — ownership-aware grouping
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildForOwnerGrouping:
    def _two_owner_builder(self):
        findings = [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.HIGH, owner="@auth"),
            _finding("F-C", severity=Severity.LOW, owner="@api"),
        ]
        return _builder(findings)

    def test_only_owner_findings_returned(self):
        ctx = self._two_owner_builder().build_for_owner("@auth")
        ids = {f["id"] for f in ctx.owned_findings}
        assert "F-C" not in ids

    def test_findings_sorted_by_severity_desc(self):
        ctx = self._two_owner_builder().build_for_owner("@auth")
        weights = [f["severity_weight"] for f in ctx.owned_findings]
        assert weights == sorted(weights, reverse=True)

    def test_attack_paths_filtered_to_owner(self):
        findings = [
            _finding("F-A", owner="@auth"),
            _finding("F-B", owner="@api"),
        ]
        ap_auth = _mock_attack_path("F-A", "path-1")
        ap_api = _mock_attack_path("F-B", "path-2")
        ctx = _builder(findings, attack_paths=[ap_auth, ap_api]).build_for_owner("@auth")
        path_ids = {p["id"] for p in ctx.attack_paths}
        assert "path-1" in path_ids
        assert "path-2" not in path_ids

    def test_owner_evidence_has_finding_refs(self):
        ctx = self._two_owner_builder().build_for_owner("@auth")
        finding_refs = ctx.evidence.ref_ids(EvidenceKind.FINDING)
        assert "F-A" in finding_refs
        assert "F-B" in finding_refs

    def test_owner_summary_populated_when_rar_present(self):
        f = _finding("F-001", owner="@auth")
        rar = _risk_report("@auth")
        ctx = _builder([f], rar=rar).build_for_owner("@auth")
        assert ctx.owner_summary is not None

    def test_owner_summary_none_without_rar(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert ctx.owner_summary is None


# ══════════════════════════════════════════════════════════════════════════════
# 9. build_for_attack_path() — contract
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildForAttackPath:
    def test_returns_copilot_context(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert isinstance(ctx, CopilotContext)

    def test_context_type_is_attack_path(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert ctx.context_type == CopilotContextType.ATTACK_PATH.value

    def test_attack_path_dict_populated(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert ctx.attack_path is not None
        assert ctx.attack_path["id"] == "path-1"

    def test_finding_dict_populated(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert ctx.finding is not None
        assert ctx.finding["id"] == "F-001"

    def test_path_length_set(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1", path=["ep", "mid", "F-001"])
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert ctx.path_length == 3

    def test_entrypoint_node_id_set(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1", path=["ep-entry", "F-001"])
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert ctx.entrypoint_node_id == "ep-entry"

    def test_unknown_path_id_returns_empty_context(self):
        ctx = _builder([]).build_for_attack_path("nonexistent-path")
        assert ctx.attack_path is None
        assert ctx.context_type == CopilotContextType.ATTACK_PATH.value

    def test_questions_generated(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert len(ctx.questions) > 0


# ══════════════════════════════════════════════════════════════════════════════
# 10. build_overview() — contract
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildOverview:
    def _builder_with_data(self):
        findings = [
            _finding("F-C", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-H", severity=Severity.HIGH, owner="@api"),
            _finding("F-M", severity=Severity.MEDIUM, owner="@auth"),
        ]
        rr = _multi_reach([
            ("F-C", ReachabilityStatus.REACHABLE, ReachabilityConfidence.HIGH),
            ("F-H", ReachabilityStatus.UNREACHABLE, ReachabilityConfidence.HIGH),
            ("F-M", ReachabilityStatus.UNKNOWN, ReachabilityConfidence.LOW),
        ])
        return _builder(findings, rr=rr)

    def test_returns_copilot_context(self):
        ctx = self._builder_with_data().build_overview()
        assert isinstance(ctx, CopilotContext)

    def test_context_type_is_overview(self):
        ctx = self._builder_with_data().build_overview()
        assert ctx.context_type == CopilotContextType.OVERVIEW.value

    def test_query_ref_is_overview(self):
        ctx = self._builder_with_data().build_overview()
        assert ctx.query_ref == "overview"

    def test_risk_summary_populated(self):
        ctx = self._builder_with_data().build_overview()
        assert ctx.risk_summary is not None

    def test_risk_summary_total_findings(self):
        ctx = self._builder_with_data().build_overview()
        assert ctx.risk_summary["total_findings"] == 3

    def test_top_findings_populated(self):
        ctx = self._builder_with_data().build_overview()
        assert len(ctx.top_findings) > 0

    def test_top_findings_sorted_severity_desc(self):
        ctx = self._builder_with_data().build_overview()
        weights = [f["severity_weight"] for f in ctx.top_findings]
        assert weights == sorted(weights, reverse=True)

    def test_reachable_count(self):
        ctx = self._builder_with_data().build_overview()
        assert ctx.reachable_count == 1


# ══════════════════════════════════════════════════════════════════════════════
# 11. build_overview() — top_n parameter
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildOverviewTopN:
    def _builder_5_findings(self):
        findings = [
            _finding(f"F-{i:03d}", severity=Severity.HIGH, owner=f"@team{i}")
            for i in range(5)
        ]
        return _builder(findings)

    def test_default_top_n_10_with_fewer_findings(self):
        ctx = self._builder_5_findings().build_overview(top_n=10)
        assert len(ctx.top_findings) == 5

    def test_top_n_limits_findings(self):
        ctx = self._builder_5_findings().build_overview(top_n=3)
        assert len(ctx.top_findings) == 3

    def test_top_n_limits_owners(self):
        ctx = self._builder_5_findings().build_overview(top_n=2)
        assert len(ctx.top_owners) <= 2

    def test_top_n_minimum_1(self):
        ctx = self._builder_5_findings().build_overview(top_n=0)
        assert len(ctx.top_findings) >= 1


# ══════════════════════════════════════════════════════════════════════════════
# 12. summarize() — finding summary
# ══════════════════════════════════════════════════════════════════════════════

class TestSummarizeFinding:
    def _ctx(self):
        f = _finding("F-001", severity=Severity.CRITICAL, owner="@sec")
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        builder = _builder([f], rr=rr)
        return builder, builder.build_for_finding("F-001")

    def test_returns_summary(self):
        builder, ctx = self._ctx()
        assert isinstance(builder.summarize(ctx), CopilotContextSummary)

    def test_context_type_finding(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).context_type == "finding"

    def test_severity_in_summary(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).severity == "critical"

    def test_reachability_in_summary(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).reachability_status == "reachable"

    def test_owner_in_summary(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).owner == "@sec"

    def test_headline_non_empty(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).headline


# ══════════════════════════════════════════════════════════════════════════════
# 13. summarize() — owner summary
# ══════════════════════════════════════════════════════════════════════════════

class TestSummarizeOwner:
    def _ctx(self):
        f = _finding("F-001", owner="@auth")
        builder = _builder([f])
        return builder, builder.build_for_owner("@auth")

    def test_context_type_owner(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).context_type == "owner"

    def test_owner_name_in_summary(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).owner == "@auth"

    def test_finding_count_in_summary(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).finding_count == 1

    def test_headline_mentions_owner(self):
        builder, ctx = self._ctx()
        assert "@auth" in builder.summarize(ctx).headline


# ══════════════════════════════════════════════════════════════════════════════
# 14. summarize() — attack path summary
# ══════════════════════════════════════════════════════════════════════════════

class TestSummarizeAttackPath:
    def _ctx(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-abc", "HIGH")
        builder = _builder([f], attack_paths=[ap])
        return builder, builder.build_for_attack_path("path-abc")

    def test_context_type_attack_path(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).context_type == "attack_path"

    def test_reachability_status_reachable(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).reachability_status == "reachable"

    def test_finding_count_1(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).finding_count == 1

    def test_headline_mentions_path_id(self):
        builder, ctx = self._ctx()
        assert "path-abc" in builder.summarize(ctx).headline


# ══════════════════════════════════════════════════════════════════════════════
# 15. summarize() — overview summary
# ══════════════════════════════════════════════════════════════════════════════

class TestSummarizeOverview:
    def _ctx(self):
        findings = [_finding("F-001"), _finding("F-002", owner="@api")]
        builder = _builder(findings)
        return builder, builder.build_overview()

    def test_context_type_overview(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).context_type == "overview"

    def test_headline_non_empty(self):
        builder, ctx = self._ctx()
        assert builder.summarize(ctx).headline

    def test_no_findings_headline(self):
        builder = _builder([])
        ctx = builder.build_overview()
        summary = builder.summarize(ctx)
        assert summary.headline  # must be non-empty even with no findings

    def test_attack_path_count_in_overview(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        builder = _builder([f], attack_paths=[ap])
        ctx = builder.build_overview()
        assert builder.summarize(ctx).attack_path_count >= 1


# ══════════════════════════════════════════════════════════════════════════════
# 16. Determinism — build_for_finding
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismFinding:
    def _make_findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.HIGH, owner="@auth"),
        ]

    def test_same_order_same_context_id(self):
        findings = self._make_findings()
        b = _builder(findings)
        assert b.build_for_finding("F-A").context_id == b.build_for_finding("F-A").context_id

    def test_reversed_order_same_context_id(self):
        findings = self._make_findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_for_finding("F-A").context_id == b2.build_for_finding("F-A").context_id

    def test_same_questions_different_finding_order(self):
        findings = self._make_findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        q1 = b1.build_for_finding("F-A").questions
        q2 = b2.build_for_finding("F-A").questions
        assert q1 == q2

    def test_related_findings_same_different_order(self):
        findings = self._make_findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert (
            b1.build_for_finding("F-A").related_findings
            == b2.build_for_finding("F-A").related_findings
        )

    def test_all_permutations_same_context(self):
        findings = self._make_findings()
        results = [_builder(list(p)).build_for_finding("F-A") for p in permutations(findings)]
        first = results[0]
        assert all(r == first for r in results)

    def test_context_id_stable_across_calls(self):
        f = _finding("F-001")
        b = _builder([f])
        ctx1 = b.build_for_finding("F-001")
        ctx2 = b.build_for_finding("F-001")
        assert ctx1 == ctx2


# ══════════════════════════════════════════════════════════════════════════════
# 17. Determinism — build_for_owner
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismOwner:
    def _findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.HIGH, owner="@auth"),
            _finding("F-C", severity=Severity.MEDIUM, owner="@auth"),
        ]

    def test_same_owned_findings_different_order(self):
        findings = self._findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_for_owner("@auth").owned_findings == b2.build_for_owner("@auth").owned_findings

    def test_same_questions_different_order(self):
        findings = self._findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_for_owner("@auth").questions == b2.build_for_owner("@auth").questions

    def test_context_id_same_different_order(self):
        findings = self._findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_for_owner("@auth").context_id == b2.build_for_owner("@auth").context_id

    def test_all_permutations_same_context(self):
        findings = self._findings()
        results = [_builder(list(p)).build_for_owner("@auth") for p in permutations(findings)]
        first = results[0]
        assert all(r == first for r in results)


# ══════════════════════════════════════════════════════════════════════════════
# 18. Determinism — build_overview
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismOverview:
    def _findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.HIGH, owner="@api"),
            _finding("F-C", severity=Severity.MEDIUM, owner="@auth"),
        ]

    def test_top_findings_same_different_order(self):
        findings = self._findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_overview().top_findings == b2.build_overview().top_findings

    def test_top_owners_same_different_order(self):
        findings = self._findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_overview().top_owners == b2.build_overview().top_owners

    def test_risk_summary_same_different_order(self):
        findings = self._findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_overview().risk_summary == b2.build_overview().risk_summary

    def test_all_permutations_same_overview(self):
        findings = self._findings()
        results = [_builder(list(p)).build_overview() for p in permutations(findings)]
        first = results[0]
        assert all(r == first for r in results)


# ══════════════════════════════════════════════════════════════════════════════
# 19. Graceful degradation — no reachability report
# ══════════════════════════════════════════════════════════════════════════════

class TestGracefulDegradationNoReachability:
    def test_build_for_finding_no_reachability(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.reachability is None

    def test_build_for_owner_no_reachability(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert isinstance(ctx, CopilotContext)

    def test_build_overview_no_reachability(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_overview()
        assert ctx.reachable_count == 0
        assert ctx.unreachable_count == 0

    def test_overview_risk_summary_no_reachability(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_overview()
        assert ctx.risk_summary["reachable_findings"] == 0

    def test_questions_still_generated_without_reachability(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert len(ctx.questions) > 0

    def test_overview_with_no_findings(self):
        ctx = _builder([]).build_overview()
        assert ctx.risk_summary["total_findings"] == 0
        assert ctx.top_findings == ()


# ══════════════════════════════════════════════════════════════════════════════
# 20. Graceful degradation — no RiskAttributionReport
# ══════════════════════════════════════════════════════════════════════════════

class TestGracefulDegradationNoRAR:
    def test_owner_summary_none_without_rar(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.owner_summary is None

    def test_build_for_owner_no_rar(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert ctx.owner_summary is None

    def test_overview_top_owners_derived_from_findings(self):
        findings = [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.LOW, owner="@api"),
        ]
        ctx = _builder(findings).build_overview()
        assert len(ctx.top_owners) == 2
        # @auth should be first (higher risk score)
        assert ctx.top_owners[0]["owner"] == "@auth"

    def test_build_for_attack_path_no_rar(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert isinstance(ctx, CopilotContext)


# ══════════════════════════════════════════════════════════════════════════════
# 21. Graceful degradation — unknown IDs
# ══════════════════════════════════════════════════════════════════════════════

class TestGracefulDegradationUnknownIds:
    def test_unknown_finding_id_no_finding_dict(self):
        ctx = _builder([]).build_for_finding("nonexistent")
        assert ctx.finding is None

    def test_unknown_finding_id_returns_context(self):
        ctx = _builder([]).build_for_finding("nonexistent")
        assert isinstance(ctx, CopilotContext)

    def test_unknown_owner_empty_owned_findings(self):
        ctx = _builder([]).build_for_owner("@nobody")
        assert ctx.owned_findings == ()

    def test_unknown_path_id_no_attack_path(self):
        ctx = _builder([]).build_for_attack_path("nonexistent")
        assert ctx.attack_path is None

    def test_unknown_path_id_returns_context(self):
        ctx = _builder([]).build_for_attack_path("nonexistent")
        assert isinstance(ctx, CopilotContext)

    def test_none_owner_finding_uses_unknown(self):
        f = _finding("F-001")
        f.owner = None
        ctx = _builder([f]).build_for_finding("F-001")
        assert ctx.owner_name == "Unknown"


# ══════════════════════════════════════════════════════════════════════════════
# 22. Questions — generated for each context type
# ══════════════════════════════════════════════════════════════════════════════

class TestQuestionsGenerated:
    def test_finding_questions_have_context_type_finding(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        assert all(q.context_type == "finding" for q in ctx.questions)

    def test_owner_questions_have_context_type_owner(self):
        f = _finding("F-001", owner="@auth")
        ctx = _builder([f]).build_for_owner("@auth")
        assert all(q.context_type == "owner" for q in ctx.questions)

    def test_attack_path_questions_have_context_type_attack_path(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        ctx = _builder([f], attack_paths=[ap]).build_for_attack_path("path-1")
        assert all(q.context_type == "attack_path" for q in ctx.questions)

    def test_overview_questions_have_context_type_overview(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_overview()
        assert all(q.context_type == "overview" for q in ctx.questions)

    def test_question_ids_are_deterministic(self):
        f = _finding("F-001")
        b1 = _builder([f])
        b2 = _builder([f])
        ids1 = {q.question_id for q in b1.build_for_finding("F-001").questions}
        ids2 = {q.question_id for q in b2.build_for_finding("F-001").questions}
        assert ids1 == ids2

    def test_questions_sorted_by_priority(self):
        f = _finding("F-001")
        ctx = _builder([f]).build_for_finding("F-001")
        priorities = [q.priority for q in ctx.questions]
        assert priorities == sorted(priorities)

    def test_reachable_finding_gets_reachability_question(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        ctx = _builder([f], rr=rr).build_for_finding("F-001")
        texts = " ".join(q.question for q in ctx.questions).lower()
        assert "reachable" in texts or "exploit" in texts

    def test_overview_questions_reference_finding_count(self):
        findings = [_finding(f"F-{i:03d}") for i in range(5)]
        ctx = _builder(findings).build_overview()
        texts = " ".join(q.question for q in ctx.questions)
        assert "5" in texts


# ══════════════════════════════════════════════════════════════════════════════
# 23. CopilotContextType enum
# ══════════════════════════════════════════════════════════════════════════════

class TestCopilotContextTypeEnum:
    def test_finding_value(self):
        assert CopilotContextType.FINDING.value == "finding"

    def test_owner_value(self):
        assert CopilotContextType.OWNER.value == "owner"

    def test_attack_path_value(self):
        assert CopilotContextType.ATTACK_PATH.value == "attack_path"

    def test_overview_value(self):
        assert CopilotContextType.OVERVIEW.value == "overview"
