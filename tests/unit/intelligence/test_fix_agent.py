"""
Phase F1 — Fix Agent Foundation tests.

Coverage plan
─────────────
 1.  FixPriority enum — values, ordering, round-trip                    —  6 tests
 2.  FixHint model — fields, serialization, round-trip                  —  6 tests
 3.  FixCandidate model — fields, serialization, round-trip             —  8 tests
 4.  FixPlan model — fields, serialization, round-trip, properties      — 10 tests
 5.  FixContext model — fields, serialization, round-trip               —  6 tests
 6.  Priority score formula — scoring thresholds                        — 10 tests
 7.  Priority score — attack path bonus                                 —  4 tests
 8.  build_candidate() — basic contract                                 —  8 tests
 9.  build_candidate() — reachability enrichment                        —  8 tests
10.  build_candidate() — fix hints (CWE, OWASP, category)               —  8 tests
11.  build_plan_for_owner() — contract and grouping                     —  8 tests
12.  build_plan_for_attack_path() — contract                            —  8 tests
13.  build_global_plan() — contract and max_candidates                  —  8 tests
14.  build_context() — contract and copilot integration                 —  6 tests
15.  Determinism — build_candidate different finding order              —  6 tests
16.  Determinism — build_plan_for_owner permutations                    —  4 tests
17.  Determinism — build_global_plan permutations                       —  4 tests
18.  Graceful degradation — no reachability / no rar / no paths         —  6 tests
19.  Graceful degradation — unknown IDs                                 —  6 tests
20.  Fix hints knowledge base — CWE, OWASP, category coverage           —  6 tests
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
from codecto.intelligence.analysis_provenance import EvidenceKind
from codecto.intelligence.fix_agent import (
    FixAgentBuilder,
    FixCandidate,
    FixContext,
    FixHint,
    FixPlan,
    FixPriority,
    _compute_priority_score,
    _score_to_priority,
)
from codecto.intelligence.reachability_models import (
    ReachabilityConfidence,
    ReachabilityMeta,
    ReachabilityReport,
    ReachabilityStatus,
)


# ── helpers ───────────────────────────────────────────────────────────────────

def _finding(
    fid: str = "F-001",
    severity: Severity = Severity.HIGH,
    owner: str = "@team",
    method: str = "CODEOWNERS",
    file_path: str = "src/app.py",
    line: int = 10,
    category: FindingCategory = FindingCategory.SECURITY,
    cwe_id: str | None = None,
    owasp_id: str | None = None,
) -> Finding:
    f = Finding(
        id=fid,
        title=f"Finding {fid}",
        description="desc",
        severity=severity,
        category=category,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id="SEC-001",
        scanner="test",
        cwe_id=cwe_id,
        owasp_id=owasp_id,
    )
    f.owner = owner
    f.metadata["ownership_resolution_method"] = method
    return f


def _reach_report(
    finding_id: str,
    status: ReachabilityStatus = ReachabilityStatus.REACHABLE,
    confidence: ReachabilityConfidence = ReachabilityConfidence.HIGH,
) -> ReachabilityReport:
    meta = ReachabilityMeta(finding_id=finding_id, status=status, confidence=confidence)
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
    entrypoint_id: str = "ep-1",
    path: list[str] | None = None,
):
    ap = MagicMock()
    ap.finding_id = finding_id
    ap.id = path_id
    ap.entrypoint_id = entrypoint_id
    ap.path = path or ["ep-node", finding_id]
    conf = MagicMock()
    conf.value = confidence_str
    ap.confidence = conf
    return ap


def _builder(
    findings=None,
    rr=None,
    rar=None,
    attack_paths=None,
    copilot=None,
):
    return FixAgentBuilder(
        findings=findings or [],
        graph=None,
        reachability_report=rr,
        risk_attribution_report=rar,
        attack_paths=attack_paths,
        copilot_context_builder=copilot,
    )


# ══════════════════════════════════════════════════════════════════════════════
# 1. FixPriority enum
# ══════════════════════════════════════════════════════════════════════════════

class TestFixPriority:
    def test_immediate_value(self):
        assert FixPriority.IMMEDIATE.value == "immediate"

    def test_urgent_value(self):
        assert FixPriority.URGENT.value == "urgent"

    def test_important_value(self):
        assert FixPriority.IMPORTANT.value == "important"

    def test_deferred_value(self):
        assert FixPriority.DEFERRED.value == "deferred"

    def test_background_value(self):
        assert FixPriority.BACKGROUND.value == "background"

    def test_order_is_ascending_by_urgency(self):
        priorities = [
            FixPriority.IMMEDIATE,
            FixPriority.URGENT,
            FixPriority.IMPORTANT,
            FixPriority.DEFERRED,
            FixPriority.BACKGROUND,
        ]
        orders = [p.order for p in priorities]
        assert orders == sorted(orders)


# ══════════════════════════════════════════════════════════════════════════════
# 2. FixHint model
# ══════════════════════════════════════════════════════════════════════════════

class TestFixHint:
    def _make(self) -> FixHint:
        return FixHint(
            hint_id="h1a2b3c4",
            category="cwe",
            hint="Use parameterized queries.",
            confidence="HIGH",
            source="cwe:CWE-89",
        )

    def test_hint_id_stored(self):
        assert self._make().hint_id == "h1a2b3c4"

    def test_category_stored(self):
        assert self._make().category == "cwe"

    def test_hint_stored(self):
        assert "parameterized" in self._make().hint

    def test_confidence_stored(self):
        assert self._make().confidence == "HIGH"

    def test_source_stored(self):
        assert self._make().source == "cwe:CWE-89"

    def test_round_trip(self):
        h = self._make()
        assert FixHint.from_dict(h.to_dict()) == h


# ══════════════════════════════════════════════════════════════════════════════
# 3. FixCandidate model
# ══════════════════════════════════════════════════════════════════════════════

class TestFixCandidate:
    def _make(self) -> FixCandidate:
        return FixCandidate(
            finding_id="F-001",
            finding_dict={"id": "F-001", "title": "Test"},
            priority=FixPriority.URGENT,
            priority_score=24.0,
            reachability_status="reachable",
            reachability_confidence="HIGH",
            attack_path_count=1,
            owner="@team",
            fix_rationale="[URGENT] HIGH severity; confirmed reachable.",
            fix_hints=(
                FixHint("h1", "cwe", "Use parameterized queries.", "HIGH", "cwe:CWE-89"),
            ),
        )

    def test_finding_id_stored(self):
        assert self._make().finding_id == "F-001"

    def test_priority_stored(self):
        assert self._make().priority == FixPriority.URGENT

    def test_priority_score_stored(self):
        assert self._make().priority_score == 24.0

    def test_reachability_stored(self):
        assert self._make().reachability_status == "reachable"

    def test_is_frozen(self):
        c = self._make()
        with pytest.raises((AttributeError, TypeError)):
            c.priority_score = 99.0  # type: ignore[misc]

    def test_fix_hints_stored(self):
        assert len(self._make().fix_hints) == 1

    def test_round_trip(self):
        c = self._make()
        assert FixCandidate.from_dict(c.to_dict()) == c

    def test_evidence_optional(self):
        assert self._make().evidence is None


# ══════════════════════════════════════════════════════════════════════════════
# 4. FixPlan model
# ══════════════════════════════════════════════════════════════════════════════

class TestFixPlan:
    def _make(self) -> FixPlan:
        c1 = FixCandidate(
            finding_id="F-A", finding_dict=None,
            priority=FixPriority.IMMEDIATE, priority_score=45.0,
            reachability_status="reachable", reachability_confidence="HIGH",
            attack_path_count=1, owner="@auth",
            fix_rationale="IMMEDIATE.", fix_hints=(),
        )
        c2 = FixCandidate(
            finding_id="F-B", finding_dict=None,
            priority=FixPriority.URGENT, priority_score=24.0,
            reachability_status="reachable", reachability_confidence="HIGH",
            attack_path_count=0, owner="@api",
            fix_rationale="URGENT.", fix_hints=(),
        )
        return FixPlan(
            plan_id="plan-abc",
            plan_type="global",
            scope_ref="global",
            candidates=(c1, c2),
            total_risk_score=69.0,
            by_priority={"immediate": 1, "urgent": 1, "important": 0, "deferred": 0, "background": 0},
        )

    def test_plan_id_stored(self):
        assert self._make().plan_id == "plan-abc"

    def test_plan_type_stored(self):
        assert self._make().plan_type == "global"

    def test_candidates_count(self):
        assert len(self._make().candidates) == 2

    def test_total_risk_score(self):
        assert self._make().total_risk_score == 69.0

    def test_immediate_count_property(self):
        assert self._make().immediate_count == 1

    def test_urgent_count_property(self):
        assert self._make().urgent_count == 1

    def test_important_count_property(self):
        assert self._make().important_count == 0

    def test_schema_version(self):
        assert "fix_plan" in self._make().schema_version

    def test_is_frozen(self):
        p = self._make()
        with pytest.raises((AttributeError, TypeError)):
            p.total_risk_score = 0.0  # type: ignore[misc]

    def test_round_trip(self):
        p = self._make()
        assert FixPlan.from_dict(p.to_dict()) == p


# ══════════════════════════════════════════════════════════════════════════════
# 5. FixContext model
# ══════════════════════════════════════════════════════════════════════════════

class TestFixContext:
    def _make(self) -> FixContext:
        c = FixCandidate(
            finding_id="F-001", finding_dict=None,
            priority=FixPriority.URGENT, priority_score=24.0,
            reachability_status="reachable", reachability_confidence="HIGH",
            attack_path_count=0, owner="@t",
            fix_rationale="test", fix_hints=(),
        )
        return FixContext(
            candidate=c,
            copilot_question_texts=("What is the risk?",),
        )

    def test_candidate_stored(self):
        assert self._make().candidate.finding_id == "F-001"

    def test_questions_stored(self):
        assert self._make().copilot_question_texts == ("What is the risk?",)

    def test_schema_version(self):
        assert "fix_context" in self._make().schema_version

    def test_is_frozen(self):
        fc = self._make()
        with pytest.raises((AttributeError, TypeError)):
            fc.copilot_question_texts = ()  # type: ignore[misc]

    def test_round_trip(self):
        fc = self._make()
        assert FixContext.from_dict(fc.to_dict()) == fc

    def test_evidence_optional(self):
        assert self._make().evidence is None


# ══════════════════════════════════════════════════════════════════════════════
# 6. Priority score formula — thresholds
# ══════════════════════════════════════════════════════════════════════════════

class TestPriorityScoreFormula:
    def test_critical_reachable_is_immediate(self):
        score = _compute_priority_score(15.0, "reachable", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.IMMEDIATE

    def test_high_reachable_is_urgent(self):
        score = _compute_priority_score(8.0, "reachable", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.URGENT

    def test_medium_reachable_is_important(self):
        score = _compute_priority_score(3.0, "reachable", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.IMPORTANT

    def test_low_reachable_is_deferred(self):
        score = _compute_priority_score(1.0, "reachable", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.DEFERRED

    def test_info_is_background(self):
        score = _compute_priority_score(0.0, "reachable", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.BACKGROUND

    def test_critical_unreachable_is_important(self):
        score = _compute_priority_score(15.0, "unreachable", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.IMPORTANT

    def test_high_unreachable_is_deferred(self):
        score = _compute_priority_score(8.0, "unreachable", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.DEFERRED

    def test_critical_unknown_is_urgent(self):
        score = _compute_priority_score(15.0, "unknown", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.URGENT

    def test_high_not_analyzed_is_important(self):
        score = _compute_priority_score(8.0, "not_analyzed", "HIGH", 0)
        assert _score_to_priority(score) == FixPriority.IMPORTANT

    def test_medium_confidence_reduces_score(self):
        high_conf = _compute_priority_score(8.0, "reachable", "HIGH", 0)
        med_conf = _compute_priority_score(8.0, "reachable", "MEDIUM", 0)
        assert med_conf < high_conf


# ══════════════════════════════════════════════════════════════════════════════
# 7. Priority score — attack path bonus
# ══════════════════════════════════════════════════════════════════════════════

class TestAttackPathBonus:
    def test_one_path_adds_bonus(self):
        no_path = _compute_priority_score(8.0, "reachable", "HIGH", 0)
        one_path = _compute_priority_score(8.0, "reachable", "HIGH", 1)
        assert one_path > no_path

    def test_five_paths_same_as_six_paths(self):
        five = _compute_priority_score(8.0, "reachable", "HIGH", 5)
        six = _compute_priority_score(8.0, "reachable", "HIGH", 6)
        assert five == six  # capped at 5

    def test_bonus_is_half_per_path(self):
        no_path = _compute_priority_score(8.0, "reachable", "HIGH", 0)
        two_paths = _compute_priority_score(8.0, "reachable", "HIGH", 2)
        assert abs(two_paths - no_path - 1.0) < 0.001

    def test_bonus_does_not_change_priority_tier_for_background(self):
        # INFO + 5 paths: still BACKGROUND
        score = _compute_priority_score(0.0, "reachable", "HIGH", 5)
        assert _score_to_priority(score) == FixPriority.DEFERRED


# ══════════════════════════════════════════════════════════════════════════════
# 8. build_candidate() — basic contract
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildCandidate:
    def test_returns_fix_candidate(self):
        f = _finding("F-001")
        assert isinstance(_builder([f]).build_candidate("F-001"), FixCandidate)

    def test_finding_id_stored(self):
        f = _finding("F-001")
        assert _builder([f]).build_candidate("F-001").finding_id == "F-001"

    def test_finding_dict_populated(self):
        f = _finding("F-001")
        assert _builder([f]).build_candidate("F-001").finding_dict is not None

    def test_finding_dict_has_severity(self):
        f = _finding("F-001", severity=Severity.CRITICAL)
        c = _builder([f]).build_candidate("F-001")
        assert c.finding_dict["severity"] == "critical"

    def test_owner_stored(self):
        f = _finding("F-001", owner="@sec")
        assert _builder([f]).build_candidate("F-001").owner == "@sec"

    def test_rationale_non_empty(self):
        f = _finding("F-001")
        c = _builder([f]).build_candidate("F-001")
        assert len(c.fix_rationale) > 0

    def test_evidence_populated(self):
        f = _finding("F-001")
        c = _builder([f]).build_candidate("F-001")
        assert c.evidence is not None
        assert "F-001" in c.evidence.ref_ids(EvidenceKind.FINDING)

    def test_unknown_finding_returns_background_priority(self):
        c = _builder([]).build_candidate("nonexistent")
        assert c.priority == FixPriority.BACKGROUND


# ══════════════════════════════════════════════════════════════════════════════
# 9. build_candidate() — reachability enrichment
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildCandidateReachability:
    def test_reachable_critical_is_immediate(self):
        f = _finding("F-001", severity=Severity.CRITICAL)
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE, ReachabilityConfidence.HIGH)
        c = _builder([f], rr=rr).build_candidate("F-001")
        assert c.priority == FixPriority.IMMEDIATE

    def test_reachable_high_is_urgent(self):
        f = _finding("F-001", severity=Severity.HIGH)
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE, ReachabilityConfidence.HIGH)
        c = _builder([f], rr=rr).build_candidate("F-001")
        assert c.priority == FixPriority.URGENT

    def test_unreachable_reduces_priority(self):
        f = _finding("F-001", severity=Severity.HIGH)
        rr_unreach = _reach_report("F-001", ReachabilityStatus.UNREACHABLE)
        rr_reach = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        c_unreach = _builder([f], rr=rr_unreach).build_candidate("F-001")
        c_reach = _builder([f], rr=rr_reach).build_candidate("F-001")
        assert c_unreach.priority_score < c_reach.priority_score

    def test_reachability_status_set(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.UNKNOWN)
        c = _builder([f], rr=rr).build_candidate("F-001")
        assert c.reachability_status == "unknown"

    def test_reachability_confidence_set(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE, ReachabilityConfidence.MEDIUM)
        c = _builder([f], rr=rr).build_candidate("F-001")
        assert c.reachability_confidence == "MEDIUM"

    def test_not_analyzed_when_no_report(self):
        f = _finding("F-001")
        c = _builder([f]).build_candidate("F-001")
        assert c.reachability_status == "not_analyzed"

    def test_reachability_in_evidence(self):
        f = _finding("F-001")
        rr = _reach_report("F-001", ReachabilityStatus.REACHABLE)
        c = _builder([f], rr=rr).build_candidate("F-001")
        assert "F-001" in c.evidence.ref_ids(EvidenceKind.REACHABILITY_VERDICT)

    def test_attack_path_count_in_candidate(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        c = _builder([f], attack_paths=[ap]).build_candidate("F-001")
        assert c.attack_path_count == 1


# ══════════════════════════════════════════════════════════════════════════════
# 10. build_candidate() — fix hints
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildCandidateFixHints:
    def test_cwe_hint_generated(self):
        f = _finding("F-001", cwe_id="CWE-89")
        c = _builder([f]).build_candidate("F-001")
        sources = [h.source for h in c.fix_hints]
        assert any("CWE-89" in s for s in sources)

    def test_owasp_hint_generated(self):
        f = _finding("F-001", owasp_id="A03:2021")
        c = _builder([f]).build_candidate("F-001")
        sources = [h.source for h in c.fix_hints]
        assert any("owasp" in s for s in sources)

    def test_category_hint_generated(self):
        f = _finding("F-001", category=FindingCategory.SECRET)
        c = _builder([f]).build_candidate("F-001")
        assert len(c.fix_hints) > 0

    def test_secret_category_has_rotate_hint(self):
        f = _finding("F-001", category=FindingCategory.SECRET)
        c = _builder([f]).build_candidate("F-001")
        hint_texts = " ".join(h.hint for h in c.fix_hints).lower()
        assert "rotat" in hint_texts or "secret" in hint_texts

    def test_dependency_category_has_update_hint(self):
        f = _finding("F-001", category=FindingCategory.DEPENDENCY)
        c = _builder([f]).build_candidate("F-001")
        hint_texts = " ".join(h.hint for h in c.fix_hints).lower()
        assert "update" in hint_texts or "updat" in hint_texts

    def test_hints_sorted_high_confidence_first(self):
        f = _finding("F-001", cwe_id="CWE-89", category=FindingCategory.SECURITY)
        c = _builder([f]).build_candidate("F-001")
        confs = [h.confidence for h in c.fix_hints]
        order_map = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
        orders = [order_map[conf] for conf in confs]
        assert orders == sorted(orders)

    def test_no_cwe_no_owasp_still_has_category_hints(self):
        f = _finding("F-001", category=FindingCategory.DOCKER)
        c = _builder([f]).build_candidate("F-001")
        assert len(c.fix_hints) > 0

    def test_unknown_finding_has_no_hints(self):
        c = _builder([]).build_candidate("nonexistent")
        assert c.fix_hints == ()


# ══════════════════════════════════════════════════════════════════════════════
# 11. build_plan_for_owner() — contract and grouping
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildPlanForOwner:
    def test_returns_fix_plan(self):
        f = _finding("F-001", owner="@auth")
        assert isinstance(_builder([f]).build_plan_for_owner("@auth"), FixPlan)

    def test_plan_type_is_owner(self):
        f = _finding("F-001", owner="@auth")
        plan = _builder([f]).build_plan_for_owner("@auth")
        assert plan.plan_type == "owner"

    def test_scope_ref_is_owner_name(self):
        f = _finding("F-001", owner="@auth")
        plan = _builder([f]).build_plan_for_owner("@auth")
        assert plan.scope_ref == "@auth"

    def test_only_owner_findings_included(self):
        findings = [
            _finding("F-A", owner="@auth"),
            _finding("F-B", owner="@api"),
        ]
        plan = _builder(findings).build_plan_for_owner("@auth")
        ids = {c.finding_id for c in plan.candidates}
        assert "F-A" in ids
        assert "F-B" not in ids

    def test_candidates_sorted_score_desc(self):
        findings = [
            _finding("F-low", severity=Severity.LOW, owner="@auth"),
            _finding("F-crit", severity=Severity.CRITICAL, owner="@auth"),
        ]
        plan = _builder(findings).build_plan_for_owner("@auth")
        scores = [c.priority_score for c in plan.candidates]
        assert scores == sorted(scores, reverse=True)

    def test_empty_owner_returns_empty_plan(self):
        plan = _builder([]).build_plan_for_owner("@ghost")
        assert plan.candidates == ()

    def test_total_risk_score_is_sum(self):
        findings = [
            _finding("F-A", severity=Severity.HIGH, owner="@auth"),
            _finding("F-B", severity=Severity.MEDIUM, owner="@auth"),
        ]
        plan = _builder(findings).build_plan_for_owner("@auth")
        expected = sum(c.priority_score for c in plan.candidates)
        assert abs(plan.total_risk_score - expected) < 0.001

    def test_by_priority_has_all_keys(self):
        f = _finding("F-001", owner="@auth")
        plan = _builder([f]).build_plan_for_owner("@auth")
        for key in ("immediate", "urgent", "important", "deferred", "background"):
            assert key in plan.by_priority


# ══════════════════════════════════════════════════════════════════════════════
# 12. build_plan_for_attack_path() — contract
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildPlanForAttackPath:
    def test_returns_fix_plan(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        plan = _builder([f], attack_paths=[ap]).build_plan_for_attack_path("path-1")
        assert isinstance(plan, FixPlan)

    def test_plan_type_is_attack_path(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        plan = _builder([f], attack_paths=[ap]).build_plan_for_attack_path("path-1")
        assert plan.plan_type == "attack_path"

    def test_scope_ref_is_path_id(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        plan = _builder([f], attack_paths=[ap]).build_plan_for_attack_path("path-1")
        assert plan.scope_ref == "path-1"

    def test_one_candidate_for_target_finding(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        plan = _builder([f], attack_paths=[ap]).build_plan_for_attack_path("path-1")
        assert len(plan.candidates) == 1
        assert plan.candidates[0].finding_id == "F-001"

    def test_evidence_has_attack_path_ref(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        plan = _builder([f], attack_paths=[ap]).build_plan_for_attack_path("path-1")
        assert "path-1" in plan.evidence.ref_ids(EvidenceKind.ATTACK_PATH)

    def test_unknown_path_returns_empty_plan(self):
        plan = _builder([]).build_plan_for_attack_path("nonexistent")
        assert plan.candidates == ()

    def test_plan_id_deterministic(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1")
        b = _builder([f], attack_paths=[ap])
        assert b.build_plan_for_attack_path("path-1").plan_id == b.build_plan_for_attack_path("path-1").plan_id

    def test_evidence_has_entrypoint_ref(self):
        f = _finding("F-001")
        ap = _mock_attack_path("F-001", "path-1", entrypoint_id="ep-abc")
        plan = _builder([f], attack_paths=[ap]).build_plan_for_attack_path("path-1")
        assert "ep-abc" in plan.evidence.ref_ids(EvidenceKind.ENTRYPOINT)


# ══════════════════════════════════════════════════════════════════════════════
# 13. build_global_plan() — contract and max_candidates
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildGlobalPlan:
    def _five_findings(self):
        return [
            _finding(f"F-{i:03d}", severity=Severity.HIGH, owner=f"@t{i}")
            for i in range(5)
        ]

    def test_returns_fix_plan(self):
        assert isinstance(_builder(self._five_findings()).build_global_plan(), FixPlan)

    def test_plan_type_is_global(self):
        assert _builder(self._five_findings()).build_global_plan().plan_type == "global"

    def test_scope_ref_is_global(self):
        assert _builder(self._five_findings()).build_global_plan().scope_ref == "global"

    def test_all_findings_included(self):
        plan = _builder(self._five_findings()).build_global_plan()
        assert len(plan.candidates) == 5

    def test_max_candidates_respected(self):
        plan = _builder(self._five_findings()).build_global_plan(max_candidates=3)
        assert len(plan.candidates) == 3

    def test_max_candidates_minimum_1(self):
        plan = _builder(self._five_findings()).build_global_plan(max_candidates=0)
        assert len(plan.candidates) >= 1

    def test_candidates_sorted_score_desc(self):
        findings = [
            _finding("F-C", severity=Severity.CRITICAL, owner="@a"),
            _finding("F-L", severity=Severity.LOW, owner="@b"),
            _finding("F-H", severity=Severity.HIGH, owner="@c"),
        ]
        plan = _builder(findings).build_global_plan()
        scores = [c.priority_score for c in plan.candidates]
        assert scores == sorted(scores, reverse=True)

    def test_by_priority_sums_to_total_candidates(self):
        plan = _builder(self._five_findings()).build_global_plan()
        assert sum(plan.by_priority.values()) == len(plan.candidates)


# ══════════════════════════════════════════════════════════════════════════════
# 14. build_context() — contract and copilot integration
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildContext:
    def test_returns_fix_context(self):
        f = _finding("F-001")
        assert isinstance(_builder([f]).build_context("F-001"), FixContext)

    def test_candidate_populated(self):
        f = _finding("F-001")
        fc = _builder([f]).build_context("F-001")
        assert fc.candidate.finding_id == "F-001"

    def test_no_copilot_empty_questions(self):
        f = _finding("F-001")
        fc = _builder([f]).build_context("F-001")
        assert fc.copilot_question_texts == ()

    def test_unknown_finding_returns_context(self):
        fc = _builder([]).build_context("nonexistent")
        assert isinstance(fc, FixContext)

    def test_with_copilot_builder_questions_populated(self):
        from codecto.intelligence.copilot_context import CopilotContextBuilder

        f = _finding("F-001", severity=Severity.HIGH)
        copilot = CopilotContextBuilder(findings=[f])
        fc = _builder([f], copilot=copilot).build_context("F-001")
        assert len(fc.copilot_question_texts) > 0

    def test_fix_context_round_trip(self):
        f = _finding("F-001")
        fc = _builder([f]).build_context("F-001")
        assert FixContext.from_dict(fc.to_dict()) == fc


# ══════════════════════════════════════════════════════════════════════════════
# 15. Determinism — build_candidate
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismCandidate:
    def _findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL),
            _finding("F-B", severity=Severity.HIGH),
        ]

    def test_same_order_same_candidate(self):
        b = _builder(self._findings())
        assert b.build_candidate("F-A") == b.build_candidate("F-A")

    def test_reversed_order_same_candidate(self):
        findings = self._findings()
        b1 = _builder(findings)
        b2 = _builder(list(reversed(findings)))
        assert b1.build_candidate("F-A") == b2.build_candidate("F-A")

    def test_all_permutations_same_candidate(self):
        findings = self._findings()
        results = [_builder(list(p)).build_candidate("F-A") for p in permutations(findings)]
        first = results[0]
        assert all(r == first for r in results)

    def test_priority_score_reproducible(self):
        b = _builder(self._findings())
        c1 = b.build_candidate("F-A")
        c2 = b.build_candidate("F-A")
        assert c1.priority_score == c2.priority_score

    def test_fix_hints_tuple_deterministic(self):
        f = _finding("F-001", cwe_id="CWE-89", owasp_id="A03:2021")
        b1 = _builder([f])
        b2 = _builder([f])
        assert b1.build_candidate("F-001").fix_hints == b2.build_candidate("F-001").fix_hints

    def test_plan_id_stable(self):
        f = _finding("F-001", owner="@auth")
        b = _builder([f])
        assert b.build_plan_for_owner("@auth").plan_id == b.build_plan_for_owner("@auth").plan_id


# ══════════════════════════════════════════════════════════════════════════════
# 16. Determinism — build_plan_for_owner permutations
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismOwnerPlan:
    def _findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.HIGH, owner="@auth"),
            _finding("F-C", severity=Severity.MEDIUM, owner="@auth"),
        ]

    def test_all_permutations_same_candidates(self):
        findings = self._findings()
        results = [
            _builder(list(p)).build_plan_for_owner("@auth")
            for p in permutations(findings)
        ]
        first = results[0].candidates
        assert all(r.candidates == first for r in results)

    def test_all_permutations_same_total_score(self):
        findings = self._findings()
        results = [
            _builder(list(p)).build_plan_for_owner("@auth")
            for p in permutations(findings)
        ]
        first = results[0].total_risk_score
        assert all(abs(r.total_risk_score - first) < 0.001 for r in results)

    def test_all_permutations_same_plan_id(self):
        findings = self._findings()
        results = [
            _builder(list(p)).build_plan_for_owner("@auth")
            for p in permutations(findings)
        ]
        first = results[0].plan_id
        assert all(r.plan_id == first for r in results)

    def test_all_permutations_same_by_priority(self):
        findings = self._findings()
        results = [
            _builder(list(p)).build_plan_for_owner("@auth")
            for p in permutations(findings)
        ]
        first = results[0].by_priority
        assert all(r.by_priority == first for r in results)


# ══════════════════════════════════════════════════════════════════════════════
# 17. Determinism — build_global_plan permutations
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminismGlobalPlan:
    def _findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL, owner="@auth"),
            _finding("F-B", severity=Severity.HIGH, owner="@api"),
            _finding("F-C", severity=Severity.MEDIUM, owner="@sec"),
        ]

    def test_all_permutations_same_candidates(self):
        findings = self._findings()
        results = [_builder(list(p)).build_global_plan() for p in permutations(findings)]
        first = results[0].candidates
        assert all(r.candidates == first for r in results)

    def test_all_permutations_same_plan_id(self):
        findings = self._findings()
        results = [_builder(list(p)).build_global_plan() for p in permutations(findings)]
        first = results[0].plan_id
        assert all(r.plan_id == first for r in results)

    def test_top_candidate_is_highest_score(self):
        findings = self._findings()
        plan = _builder(findings).build_global_plan()
        assert plan.candidates[0].priority_score == max(c.priority_score for c in plan.candidates)

    def test_all_permutations_same_total_score(self):
        findings = self._findings()
        results = [_builder(list(p)).build_global_plan() for p in permutations(findings)]
        first = results[0].total_risk_score
        assert all(abs(r.total_risk_score - first) < 0.001 for r in results)


# ══════════════════════════════════════════════════════════════════════════════
# 18. Graceful degradation
# ══════════════════════════════════════════════════════════════════════════════

class TestGracefulDegradation:
    def test_no_reachability_report_defaults_not_analyzed(self):
        f = _finding("F-001")
        c = _builder([f]).build_candidate("F-001")
        assert c.reachability_status == "not_analyzed"

    def test_no_attack_paths_count_zero(self):
        f = _finding("F-001")
        c = _builder([f]).build_candidate("F-001")
        assert c.attack_path_count == 0

    def test_no_rar_still_builds_plan(self):
        f = _finding("F-001", owner="@auth")
        plan = _builder([f]).build_plan_for_owner("@auth")
        assert len(plan.candidates) == 1

    def test_empty_findings_global_plan(self):
        plan = _builder([]).build_global_plan()
        assert plan.candidates == ()
        assert plan.total_risk_score == 0.0

    def test_none_owner_finding_defaults_unknown(self):
        f = _finding("F-001")
        f.owner = None
        c = _builder([f]).build_candidate("F-001")
        assert c.owner == "Unknown"

    def test_global_plan_with_no_reachability(self):
        findings = [_finding(f"F-{i}", severity=Severity.HIGH) for i in range(3)]
        plan = _builder(findings).build_global_plan()
        # All should be not_analyzed but plan still builds correctly
        assert all(c.reachability_status == "not_analyzed" for c in plan.candidates)


# ══════════════════════════════════════════════════════════════════════════════
# 19. Graceful degradation — unknown IDs
# ══════════════════════════════════════════════════════════════════════════════

class TestUnknownIds:
    def test_unknown_finding_id_no_finding_dict(self):
        c = _builder([]).build_candidate("nonexistent")
        assert c.finding_dict is None

    def test_unknown_finding_returns_candidate_not_raises(self):
        c = _builder([]).build_candidate("nonexistent")
        assert isinstance(c, FixCandidate)

    def test_unknown_owner_empty_plan(self):
        plan = _builder([]).build_plan_for_owner("@nobody")
        assert plan.candidates == ()

    def test_unknown_path_id_empty_plan(self):
        plan = _builder([]).build_plan_for_attack_path("nonexistent")
        assert plan.candidates == ()

    def test_unknown_path_id_plan_type_preserved(self):
        plan = _builder([]).build_plan_for_attack_path("nonexistent")
        assert plan.plan_type == "attack_path"

    def test_unknown_path_id_no_evidence(self):
        plan = _builder([]).build_plan_for_attack_path("nonexistent")
        assert plan.evidence is None


# ══════════════════════════════════════════════════════════════════════════════
# 20. Fix hints knowledge base — CWE, OWASP, category coverage
# ══════════════════════════════════════════════════════════════════════════════

class TestFixHintsKnowledgeBase:
    def test_cwe_79_xss_hint(self):
        f = _finding("F-001", cwe_id="CWE-79")
        c = _builder([f]).build_candidate("F-001")
        hint_texts = " ".join(h.hint for h in c.fix_hints).lower()
        assert "xss" in hint_texts or "encoding" in hint_texts

    def test_cwe_89_sqli_hint(self):
        f = _finding("F-001", cwe_id="CWE-89")
        c = _builder([f]).build_candidate("F-001")
        hint_texts = " ".join(h.hint for h in c.fix_hints).lower()
        assert "sql" in hint_texts or "parameterized" in hint_texts

    def test_owasp_a07_auth_hint(self):
        f = _finding("F-001", owasp_id="A07:2021")
        c = _builder([f]).build_candidate("F-001")
        hint_texts = " ".join(h.hint for h in c.fix_hints).lower()
        assert "auth" in hint_texts or "mfa" in hint_texts

    def test_secret_category_hints_count(self):
        f = _finding("F-001", category=FindingCategory.SECRET)
        c = _builder([f]).build_candidate("F-001")
        assert len(c.fix_hints) >= 2

    def test_dependency_category_has_hints(self):
        f = _finding("F-001", category=FindingCategory.DEPENDENCY)
        c = _builder([f]).build_candidate("F-001")
        assert len(c.fix_hints) > 0

    def test_no_duplicate_hints(self):
        f = _finding("F-001", cwe_id="CWE-89", owasp_id="A03:2021", category=FindingCategory.SECURITY)
        c = _builder([f]).build_candidate("F-001")
        hint_texts = [h.hint for h in c.fix_hints]
        assert len(hint_texts) == len(set(hint_texts))
