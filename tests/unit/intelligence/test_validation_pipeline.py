"""
Phase F2 — Validation Pipeline Foundation tests.

Coverage plan
─────────────
 1.  ValidationStatus enum — values, properties, ordering               —  8 tests
 2.  ValidationArtifact — fields, serialization, round-trip             —  7 tests
 3.  ValidationResult — fields, serialization, round-trip, frozen       —  9 tests
 4.  ValidationSummary — fields, serialization, round-trip, frozen      —  8 tests
 5.  ValidationReport — fields, serialization, round-trip, sorted       —  9 tests
 6.  validate_finding() — VERIFIED_FIXED                                —  7 tests
 7.  validate_finding() — PARTIALLY_FIXED                               —  6 tests
 8.  validate_finding() — STILL_PRESENT                                 —  6 tests
 9.  validate_finding() — UNVERIFIABLE                                  —  5 tests
10.  validate_finding() — fingerprint fallback                          —  5 tests
11.  validate_fix_candidate() — contract                                —  5 tests
12.  validate_fix_plan() — contract                                     —  8 tests
13.  validate_all() — contract and regression detection                 —  8 tests
14.  _build_summary() — fix_effectiveness_pct, risk_reduced             —  8 tests
15.  Determinism — ordering invariance                                  —  8 tests
16.  Round-trip serialization — all models                              —  7 tests
17.  Graceful degradation — no optional inputs                          —  6 tests
18.  Risk score comparison — with and without risk reports              —  5 tests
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
from codecto.intelligence.fix_agent import FixAgentBuilder, FixCandidate, FixPlan
from codecto.intelligence.validation_pipeline import (
    ValidationArtifact,
    ValidationPipeline,
    ValidationReport,
    ValidationResult,
    ValidationStatus,
    ValidationSummary,
    _artifact_from_finding,
    _build_summary,
    _result_id,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _finding(
    fid: str = "F-001",
    severity: Severity = Severity.HIGH,
    owner: str = "@team",
    file_path: str = "src/app.py",
    line: int = 10,
    rule_id: str = "SEC-001",
    fingerprint: str | None = None,
) -> Finding:
    f = Finding(
        id=fid,
        title=f"Finding {fid}",
        description="desc",
        severity=severity,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=line, end_line=line),
        rule_id=rule_id,
        scanner="test",
    )
    f.owner = owner
    if fingerprint is not None:
        f.fingerprint = fingerprint
    return f


def _pipeline(
    baseline: list[Finding] | None = None,
    current: list[Finding] | None = None,
    b_rr=None,
    c_rr=None,
    b_ap=None,
    c_ap=None,
) -> ValidationPipeline:
    return ValidationPipeline(
        baseline_findings=baseline or [],
        current_findings=current or [],
        baseline_risk_report=b_rr,
        current_risk_report=c_rr,
        baseline_attack_paths=b_ap,
        current_attack_paths=c_ap,
    )


def _fix_candidate(finding_id: str, owner: str = "@team") -> FixCandidate:
    return FixCandidate(
        finding_id=finding_id,
        finding_dict=None,
        priority=__import__("codecto.intelligence.fix_agent", fromlist=["FixPriority"]).FixPriority.URGENT,
        priority_score=24.0,
        reachability_status="reachable",
        reachability_confidence="HIGH",
        attack_path_count=0,
        owner=owner,
        fix_rationale="test",
        fix_hints=(),
    )


def _simple_plan(*finding_ids: str) -> FixPlan:
    candidates = tuple(_fix_candidate(fid) for fid in finding_ids)
    return FixPlan(
        plan_id=f"plan-{''.join(finding_ids[:3])}",
        plan_type="test",
        scope_ref="test-scope",
        candidates=candidates,
        total_risk_score=sum(c.priority_score for c in candidates),
        by_priority={"immediate": 0, "urgent": len(candidates), "important": 0, "deferred": 0, "background": 0},
    )


def _result(
    finding_id: str = "F-001",
    status: ValidationStatus = ValidationStatus.VERIFIED_FIXED,
    risk_before: float | None = 8.0,
    risk_after: float | None = 0.0,
) -> ValidationResult:
    return ValidationResult(
        result_id=_result_id(finding_id),
        finding_id=finding_id,
        status=status,
        status_reason="Test reason.",
        baseline_artifact=None,
        current_artifact=None,
        risk_score_before=risk_before,
        risk_score_after=risk_after,
        attack_path_count_before=0,
        attack_path_count_after=0,
    )


# ══════════════════════════════════════════════════════════════════════════════
# 1. ValidationStatus enum
# ══════════════════════════════════════════════════════════════════════════════

class TestValidationStatus:
    def test_verified_fixed_value(self):
        assert ValidationStatus.VERIFIED_FIXED.value == "verified_fixed"

    def test_partially_fixed_value(self):
        assert ValidationStatus.PARTIALLY_FIXED.value == "partially_fixed"

    def test_still_present_value(self):
        assert ValidationStatus.STILL_PRESENT.value == "still_present"

    def test_unverifiable_value(self):
        assert ValidationStatus.UNVERIFIABLE.value == "unverifiable"

    def test_regression_value(self):
        assert ValidationStatus.REGRESSION.value == "regression"

    def test_is_positive_verified_fixed(self):
        assert ValidationStatus.VERIFIED_FIXED.is_positive

    def test_is_positive_partially_fixed(self):
        assert ValidationStatus.PARTIALLY_FIXED.is_positive

    def test_is_positive_still_present_false(self):
        assert not ValidationStatus.STILL_PRESENT.is_positive


# ══════════════════════════════════════════════════════════════════════════════
# 2. ValidationArtifact
# ══════════════════════════════════════════════════════════════════════════════

class TestValidationArtifact:
    def _make(self) -> ValidationArtifact:
        return ValidationArtifact(
            finding_id="F-001",
            severity="high",
            severity_weight=8.0,
            category="security",
            rule_id="SEC-001",
            file_path="src/app.py",
            start_line=42,
            fingerprint="abc123",
            owner="@auth",
        )

    def test_finding_id_stored(self):
        assert self._make().finding_id == "F-001"

    def test_severity_stored(self):
        assert self._make().severity == "high"

    def test_severity_weight_stored(self):
        assert self._make().severity_weight == 8.0

    def test_fingerprint_stored(self):
        assert self._make().fingerprint == "abc123"

    def test_is_frozen(self):
        a = self._make()
        with pytest.raises((AttributeError, TypeError)):
            a.severity = "critical"  # type: ignore[misc]

    def test_round_trip(self):
        a = self._make()
        assert ValidationArtifact.from_dict(a.to_dict()) == a

    def test_from_finding_helper(self):
        f = _finding("F-001", severity=Severity.CRITICAL)
        artifact = _artifact_from_finding(f)
        assert artifact.finding_id == "F-001"
        assert artifact.severity == "critical"
        assert artifact.severity_weight == 15.0


# ══════════════════════════════════════════════════════════════════════════════
# 3. ValidationResult
# ══════════════════════════════════════════════════════════════════════════════

class TestValidationResult:
    def _make(self) -> ValidationResult:
        return _result("F-001", ValidationStatus.VERIFIED_FIXED)

    def test_finding_id_stored(self):
        assert self._make().finding_id == "F-001"

    def test_status_stored(self):
        assert self._make().status == ValidationStatus.VERIFIED_FIXED

    def test_result_id_deterministic(self):
        r1 = _result("F-001")
        r2 = _result("F-001")
        assert r1.result_id == r2.result_id

    def test_result_id_differs_per_finding(self):
        assert _result("F-001").result_id != _result("F-002").result_id

    def test_risk_score_before_stored(self):
        assert self._make().risk_score_before == 8.0

    def test_risk_score_after_stored(self):
        assert self._make().risk_score_after == 0.0

    def test_is_frozen(self):
        r = self._make()
        with pytest.raises((AttributeError, TypeError)):
            r.status = ValidationStatus.STILL_PRESENT  # type: ignore[misc]

    def test_round_trip(self):
        r = self._make()
        assert ValidationResult.from_dict(r.to_dict()) == r

    def test_schema_version_in_dict(self):
        assert "schema_version" in self._make().to_dict()


# ══════════════════════════════════════════════════════════════════════════════
# 4. ValidationSummary
# ══════════════════════════════════════════════════════════════════════════════

class TestValidationSummary:
    def _make(self) -> ValidationSummary:
        return ValidationSummary(
            total_validated=10,
            verified_fixed=4,
            partially_fixed=2,
            still_present=3,
            unverifiable=1,
            regression_count=0,
            risk_reduced_total=36.0,
            fix_effectiveness_pct=60.0,
        )

    def test_total_validated_stored(self):
        assert self._make().total_validated == 10

    def test_verified_fixed_stored(self):
        assert self._make().verified_fixed == 4

    def test_fix_effectiveness_stored(self):
        assert self._make().fix_effectiveness_pct == 60.0

    def test_risk_reduced_stored(self):
        assert self._make().risk_reduced_total == 36.0

    def test_is_frozen(self):
        s = self._make()
        with pytest.raises((AttributeError, TypeError)):
            s.verified_fixed = 99  # type: ignore[misc]

    def test_round_trip(self):
        s = self._make()
        assert ValidationSummary.from_dict(s.to_dict()) == s

    def test_schema_version_in_dict(self):
        assert "schema_version" in self._make().to_dict()

    def test_regression_count_defaults_zero_on_deserialize(self):
        d = self._make().to_dict()
        d.pop("regression_count")
        s = ValidationSummary.from_dict(d)
        assert s.regression_count == 0


# ══════════════════════════════════════════════════════════════════════════════
# 5. ValidationReport
# ══════════════════════════════════════════════════════════════════════════════

class TestValidationReport:
    def _make(self) -> ValidationReport:
        results = (
            _result("F-B"),
            _result("F-A"),
        )
        summary = ValidationSummary(
            total_validated=2, verified_fixed=2,
            partially_fixed=0, still_present=0, unverifiable=0,
            regression_count=0, risk_reduced_total=16.0, fix_effectiveness_pct=100.0,
        )
        return ValidationReport(
            report_id="rpt-abc",
            scope="all",
            results=results,
            summary=summary,
        )

    def test_report_id_stored(self):
        assert self._make().report_id == "rpt-abc"

    def test_scope_stored(self):
        assert self._make().scope == "all"

    def test_results_count(self):
        assert len(self._make().results) == 2

    def test_summary_stored(self):
        assert self._make().summary.total_validated == 2

    def test_is_frozen(self):
        r = self._make()
        with pytest.raises((AttributeError, TypeError)):
            r.scope = "other"  # type: ignore[misc]

    def test_round_trip(self):
        r = self._make()
        assert ValidationReport.from_dict(r.to_dict()) == r

    def test_schema_version_in_dict(self):
        assert "schema_version" in self._make().to_dict()

    def test_evidence_optional(self):
        assert self._make().evidence is None

    def test_scope_preserved_on_deserialize(self):
        r = self._make()
        assert ValidationReport.from_dict(r.to_dict()).scope == "all"


# ══════════════════════════════════════════════════════════════════════════════
# 6. validate_finding() — VERIFIED_FIXED
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateFindingVerifiedFixed:
    def test_finding_removed_is_verified_fixed(self):
        baseline = [_finding("F-001")]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.status == ValidationStatus.VERIFIED_FIXED

    def test_status_reason_non_empty(self):
        baseline = [_finding("F-001")]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert len(result.status_reason) > 0

    def test_risk_score_after_is_zero(self):
        baseline = [_finding("F-001", severity=Severity.CRITICAL)]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.risk_score_after == 0.0

    def test_risk_score_before_is_severity_weight(self):
        baseline = [_finding("F-001", severity=Severity.HIGH)]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.risk_score_before == 8.0

    def test_baseline_artifact_populated(self):
        baseline = [_finding("F-001")]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.baseline_artifact is not None
        assert result.baseline_artifact.finding_id == "F-001"

    def test_current_artifact_is_none(self):
        baseline = [_finding("F-001")]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.current_artifact is None

    def test_evidence_populated(self):
        baseline = [_finding("F-001")]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.evidence is not None
        assert "F-001" in result.evidence.ref_ids(EvidenceKind.FINDING)


# ══════════════════════════════════════════════════════════════════════════════
# 7. validate_finding() — PARTIALLY_FIXED
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateFindingPartiallyFixed:
    def test_severity_reduced_is_partially_fixed(self):
        baseline = [_finding("F-001", severity=Severity.CRITICAL)]
        current = [_finding("F-001", severity=Severity.LOW)]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert result.status == ValidationStatus.PARTIALLY_FIXED

    def test_critical_to_medium_is_partially_fixed(self):
        baseline = [_finding("F-001", severity=Severity.CRITICAL)]
        current = [_finding("F-001", severity=Severity.MEDIUM)]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert result.status == ValidationStatus.PARTIALLY_FIXED

    def test_both_artifacts_populated(self):
        baseline = [_finding("F-001", severity=Severity.HIGH)]
        current = [_finding("F-001", severity=Severity.LOW)]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert result.baseline_artifact is not None
        assert result.current_artifact is not None

    def test_reason_mentions_severity_change(self):
        baseline = [_finding("F-001", severity=Severity.HIGH)]
        current = [_finding("F-001", severity=Severity.LOW)]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert "high" in result.status_reason.lower() or "low" in result.status_reason.lower()

    def test_risk_score_after_is_lower(self):
        baseline = [_finding("F-001", severity=Severity.HIGH)]
        current = [_finding("F-001", severity=Severity.LOW)]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert result.risk_score_after < result.risk_score_before

    def test_same_severity_is_not_partially_fixed(self):
        baseline = [_finding("F-001", severity=Severity.HIGH)]
        current = [_finding("F-001", severity=Severity.HIGH)]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert result.status != ValidationStatus.PARTIALLY_FIXED


# ══════════════════════════════════════════════════════════════════════════════
# 8. validate_finding() — STILL_PRESENT
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateFindingStillPresent:
    def test_same_severity_is_still_present(self):
        f = _finding("F-001", severity=Severity.HIGH)
        result = _pipeline(baseline=[f], current=[f]).validate_finding("F-001")
        assert result.status == ValidationStatus.STILL_PRESENT

    def test_severity_increased_is_still_present(self):
        baseline = [_finding("F-001", severity=Severity.MEDIUM)]
        current = [_finding("F-001", severity=Severity.CRITICAL)]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert result.status == ValidationStatus.STILL_PRESENT

    def test_both_artifacts_populated(self):
        f = _finding("F-001")
        result = _pipeline(baseline=[f], current=[f]).validate_finding("F-001")
        assert result.baseline_artifact is not None
        assert result.current_artifact is not None

    def test_risk_score_before_matches_severity(self):
        f = _finding("F-001", severity=Severity.HIGH)
        result = _pipeline(baseline=[f], current=[f]).validate_finding("F-001")
        assert result.risk_score_before == 8.0

    def test_risk_score_after_non_zero(self):
        f = _finding("F-001", severity=Severity.HIGH)
        result = _pipeline(baseline=[f], current=[f]).validate_finding("F-001")
        assert result.risk_score_after is not None
        assert result.risk_score_after > 0

    def test_result_id_deterministic(self):
        f = _finding("F-001")
        r1 = _pipeline(baseline=[f], current=[f]).validate_finding("F-001")
        r2 = _pipeline(baseline=[f], current=[f]).validate_finding("F-001")
        assert r1.result_id == r2.result_id


# ══════════════════════════════════════════════════════════════════════════════
# 9. validate_finding() — UNVERIFIABLE
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateFindingUnverifiable:
    def test_not_in_baseline_is_unverifiable(self):
        result = _pipeline(baseline=[], current=[]).validate_finding("nonexistent")
        assert result.status == ValidationStatus.UNVERIFIABLE

    def test_unverifiable_has_no_baseline_artifact(self):
        result = _pipeline().validate_finding("nonexistent")
        assert result.baseline_artifact is None

    def test_unverifiable_has_no_current_artifact(self):
        result = _pipeline().validate_finding("nonexistent")
        assert result.current_artifact is None

    def test_unverifiable_reason_non_empty(self):
        result = _pipeline().validate_finding("nonexistent")
        assert len(result.status_reason) > 0

    def test_unverifiable_risk_scores_are_none(self):
        result = _pipeline().validate_finding("nonexistent")
        assert result.risk_score_before is None
        assert result.risk_score_after is None


# ══════════════════════════════════════════════════════════════════════════════
# 10. validate_finding() — fingerprint fallback
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateFindingFingerprintFallback:
    def _baseline_fp(self):
        return _finding("F-OLD", severity=Severity.HIGH, fingerprint="fp-shared")

    def test_fingerprint_match_same_severity_is_still_present(self):
        baseline = [self._baseline_fp()]
        current = [_finding("F-NEW", severity=Severity.HIGH, fingerprint="fp-shared")]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-OLD")
        assert result.status == ValidationStatus.STILL_PRESENT

    def test_fingerprint_match_reduced_severity_is_partially_fixed(self):
        baseline = [self._baseline_fp()]
        current = [_finding("F-NEW", severity=Severity.LOW, fingerprint="fp-shared")]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-OLD")
        assert result.status == ValidationStatus.PARTIALLY_FIXED

    def test_fingerprint_match_reason_mentions_fingerprint(self):
        baseline = [self._baseline_fp()]
        current = [_finding("F-NEW", severity=Severity.HIGH, fingerprint="fp-shared")]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-OLD")
        assert "fingerprint" in result.status_reason.lower()

    def test_no_fingerprint_no_fallback_is_verified_fixed(self):
        baseline = [_finding("F-001", fingerprint="unique-fp")]
        current = [_finding("F-002", fingerprint="different-fp")]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        assert result.status == ValidationStatus.VERIFIED_FIXED

    def test_exact_id_takes_precedence_over_fingerprint(self):
        # Same ID in current takes precedence; fingerprint of a different
        # current finding is irrelevant.
        baseline = [_finding("F-001", severity=Severity.HIGH, fingerprint="shared-fp")]
        current = [
            _finding("F-001", severity=Severity.HIGH, fingerprint="other-fp"),
            _finding("F-002", severity=Severity.LOW, fingerprint="shared-fp"),
        ]
        result = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        # Exact ID match wins; severity unchanged → STILL_PRESENT
        assert result.status == ValidationStatus.STILL_PRESENT


# ══════════════════════════════════════════════════════════════════════════════
# 11. validate_fix_candidate()
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateFixCandidate:
    def test_returns_validation_result(self):
        f = _finding("F-001")
        result = _pipeline(baseline=[f]).validate_fix_candidate(_fix_candidate("F-001"))
        assert isinstance(result, ValidationResult)

    def test_finding_id_matches_candidate(self):
        f = _finding("F-001")
        result = _pipeline(baseline=[f]).validate_fix_candidate(_fix_candidate("F-001"))
        assert result.finding_id == "F-001"

    def test_delegates_to_validate_finding(self):
        baseline = [_finding("F-001")]
        current = [_finding("F-001", severity=Severity.LOW)]
        r1 = _pipeline(baseline=baseline, current=current).validate_finding("F-001")
        r2 = _pipeline(baseline=baseline, current=current).validate_fix_candidate(_fix_candidate("F-001"))
        assert r1 == r2

    def test_unknown_candidate_is_unverifiable(self):
        result = _pipeline().validate_fix_candidate(_fix_candidate("ghost"))
        assert result.status == ValidationStatus.UNVERIFIABLE

    def test_candidate_from_removed_finding_is_verified_fixed(self):
        baseline = [_finding("F-001")]
        result = _pipeline(baseline=baseline, current=[]).validate_fix_candidate(_fix_candidate("F-001"))
        assert result.status == ValidationStatus.VERIFIED_FIXED


# ══════════════════════════════════════════════════════════════════════════════
# 12. validate_fix_plan()
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateFixPlan:
    def test_returns_validation_report(self):
        f = _finding("F-001")
        plan = _simple_plan("F-001")
        report = _pipeline(baseline=[f]).validate_fix_plan(plan)
        assert isinstance(report, ValidationReport)

    def test_scope_is_plan_id(self):
        plan = _simple_plan("F-001")
        report = _pipeline(baseline=[_finding("F-001")]).validate_fix_plan(plan)
        assert report.scope == plan.plan_id

    def test_results_count_matches_unique_candidates(self):
        findings = [_finding("F-A"), _finding("F-B")]
        plan = _simple_plan("F-A", "F-B")
        report = _pipeline(baseline=findings).validate_fix_plan(plan)
        assert len(report.results) == 2

    def test_deduplication_by_finding_id(self):
        f = _finding("F-001")
        # Plan with duplicate candidate for same finding
        plan = _simple_plan("F-001", "F-001")
        report = _pipeline(baseline=[f]).validate_fix_plan(plan)
        assert len(report.results) == 1

    def test_summary_populated(self):
        plan = _simple_plan("F-001")
        report = _pipeline(baseline=[_finding("F-001")]).validate_fix_plan(plan)
        assert isinstance(report.summary, ValidationSummary)

    def test_empty_plan_empty_report(self):
        plan = _simple_plan()
        report = _pipeline().validate_fix_plan(plan)
        assert report.results == ()
        assert report.summary.total_validated == 0

    def test_results_sorted_by_finding_id(self):
        findings = [_finding("F-C"), _finding("F-A"), _finding("F-B")]
        plan = _simple_plan("F-C", "F-A", "F-B")
        report = _pipeline(baseline=findings).validate_fix_plan(plan)
        ids = [r.finding_id for r in report.results]
        assert ids == sorted(ids)

    def test_report_id_deterministic(self):
        plan = _simple_plan("F-001")
        r1 = _pipeline(baseline=[_finding("F-001")]).validate_fix_plan(plan)
        r2 = _pipeline(baseline=[_finding("F-001")]).validate_fix_plan(plan)
        assert r1.report_id == r2.report_id


# ══════════════════════════════════════════════════════════════════════════════
# 13. validate_all()
# ══════════════════════════════════════════════════════════════════════════════

class TestValidateAll:
    def test_returns_validation_report(self):
        baseline = [_finding("F-001")]
        assert isinstance(_pipeline(baseline=baseline).validate_all(), ValidationReport)

    def test_scope_is_all(self):
        report = _pipeline().validate_all()
        assert report.scope == "all"

    def test_all_baseline_findings_validated(self):
        baseline = [_finding("F-A"), _finding("F-B"), _finding("F-C")]
        report = _pipeline(baseline=baseline, current=[]).validate_all()
        assert report.summary.total_validated == 3

    def test_results_sorted_by_finding_id(self):
        baseline = [_finding("F-C"), _finding("F-A"), _finding("F-B")]
        report = _pipeline(baseline=baseline, current=[]).validate_all()
        ids = [r.finding_id for r in report.results]
        assert ids == sorted(ids)

    def test_empty_baseline_empty_report(self):
        report = _pipeline().validate_all()
        assert report.results == ()
        assert report.summary.total_validated == 0

    def test_all_removed_all_verified_fixed(self):
        baseline = [_finding("F-A"), _finding("F-B")]
        report = _pipeline(baseline=baseline, current=[]).validate_all()
        assert report.summary.verified_fixed == 2

    def test_regression_status_counted_in_summary(self):
        # When a ValidationResult carries REGRESSION status, the summary
        # counts it correctly.  Regression is produced externally (e.g. in a
        # multi-run pipeline) and propagates through _build_summary.
        results = [
            _result("F-REGRESS", ValidationStatus.REGRESSION, None, 8.0),
        ]
        summary = _build_summary(results)
        assert summary.regression_count == 1

    def test_fingerprint_match_different_id_is_still_present_not_regression(self):
        # When a baseline finding is absent by ID but its fingerprint matches a
        # current finding with a DIFFERENT ID, the fingerprint fallback
        # correctly returns STILL_PRESENT (the vulnerability still exists,
        # re-labeled under a new finding ID).
        baseline = [_finding("F-001", fingerprint="fp-x")]
        current = [_finding("F-NEW", fingerprint="fp-x")]
        report = _pipeline(baseline=baseline, current=current).validate_all()
        result = next(r for r in report.results if r.finding_id == "F-001")
        assert result.status == ValidationStatus.STILL_PRESENT

    def test_summary_counts_consistent(self):
        baseline = [
            _finding("F-A", severity=Severity.CRITICAL),
            _finding("F-B", severity=Severity.HIGH),
        ]
        current = [_finding("F-B", severity=Severity.LOW)]
        report = _pipeline(baseline=baseline, current=current).validate_all()
        s = report.summary
        total = s.verified_fixed + s.partially_fixed + s.still_present + s.unverifiable + s.regression_count
        assert total == len(report.results)


# ══════════════════════════════════════════════════════════════════════════════
# 14. _build_summary() — fix_effectiveness_pct, risk_reduced
# ══════════════════════════════════════════════════════════════════════════════

class TestBuildSummary:
    def test_all_verified_fixed_100_pct(self):
        results = [_result("F-A", ValidationStatus.VERIFIED_FIXED),
                   _result("F-B", ValidationStatus.VERIFIED_FIXED)]
        summary = _build_summary(results)
        assert summary.fix_effectiveness_pct == 100.0

    def test_none_fixed_zero_pct(self):
        results = [_result("F-A", ValidationStatus.STILL_PRESENT, 8.0, 8.0)]
        summary = _build_summary(results)
        assert summary.fix_effectiveness_pct == 0.0

    def test_empty_results_zero_pct(self):
        summary = _build_summary([])
        assert summary.fix_effectiveness_pct == 0.0

    def test_50_pct_effectiveness(self):
        results = [
            _result("F-A", ValidationStatus.VERIFIED_FIXED, 8.0, 0.0),
            _result("F-B", ValidationStatus.STILL_PRESENT, 8.0, 8.0),
        ]
        summary = _build_summary(results)
        assert summary.fix_effectiveness_pct == 50.0

    def test_risk_reduced_total_for_verified_fixed(self):
        results = [_result("F-A", ValidationStatus.VERIFIED_FIXED, 8.0, 0.0)]
        summary = _build_summary(results)
        assert summary.risk_reduced_total == 8.0

    def test_risk_reduced_total_for_partially_fixed(self):
        results = [_result("F-A", ValidationStatus.PARTIALLY_FIXED, 8.0, 3.0)]
        summary = _build_summary(results)
        assert abs(summary.risk_reduced_total - 5.0) < 0.001

    def test_risk_not_reduced_when_severity_increases(self):
        results = [_result("F-A", ValidationStatus.STILL_PRESENT, 3.0, 8.0)]
        summary = _build_summary(results)
        assert summary.risk_reduced_total == 0.0

    def test_counts_sum_to_total(self):
        results = [
            _result("F-A", ValidationStatus.VERIFIED_FIXED, 8.0, 0.0),
            _result("F-B", ValidationStatus.STILL_PRESENT, 3.0, 3.0),
            _result("F-C", ValidationStatus.UNVERIFIABLE, None, None),
        ]
        summary = _build_summary(results)
        total = (summary.verified_fixed + summary.partially_fixed +
                 summary.still_present + summary.unverifiable + summary.regression_count)
        assert total == summary.total_validated


# ══════════════════════════════════════════════════════════════════════════════
# 15. Determinism — ordering invariance
# ══════════════════════════════════════════════════════════════════════════════

class TestDeterminism:
    def _findings(self):
        return [
            _finding("F-A", severity=Severity.CRITICAL),
            _finding("F-B", severity=Severity.HIGH),
            _finding("F-C", severity=Severity.MEDIUM),
        ]

    def test_validate_finding_same_result_twice(self):
        baseline = [_finding("F-001")]
        p = _pipeline(baseline=baseline)
        assert p.validate_finding("F-001") == p.validate_finding("F-001")

    def test_validate_all_baseline_order_invariant(self):
        findings = self._findings()
        results = [
            _pipeline(baseline=list(perm), current=[]).validate_all()
            for perm in permutations(findings)
        ]
        first = results[0].results
        assert all(r.results == first for r in results)

    def test_validate_all_report_id_invariant(self):
        findings = self._findings()
        results = [
            _pipeline(baseline=list(perm), current=[]).validate_all()
            for perm in permutations(findings)
        ]
        first = results[0].report_id
        assert all(r.report_id == first for r in results)

    def test_validate_all_summary_invariant(self):
        findings = self._findings()
        results = [
            _pipeline(baseline=list(perm), current=[]).validate_all()
            for perm in permutations(findings)
        ]
        first = results[0].summary
        assert all(r.summary == first for r in results)

    def test_result_id_stable_across_calls(self):
        f = _finding("F-001")
        p = _pipeline(baseline=[f])
        assert p.validate_finding("F-001").result_id == p.validate_finding("F-001").result_id

    def test_validate_fix_plan_ordering_invariant(self):
        findings = [_finding("F-A"), _finding("F-B"), _finding("F-C")]
        plan = _simple_plan("F-C", "F-A", "F-B")
        report = _pipeline(baseline=findings).validate_fix_plan(plan)
        ids = [r.finding_id for r in report.results]
        assert ids == sorted(ids)

    def test_validate_all_results_sorted_ascending(self):
        findings = [_finding("F-C"), _finding("F-A"), _finding("F-B")]
        report = _pipeline(baseline=findings, current=[]).validate_all()
        ids = [r.finding_id for r in report.results]
        assert ids == sorted(ids)

    def test_validate_fix_plan_report_id_deterministic(self):
        findings = [_finding("F-A"), _finding("F-B")]
        plan = _simple_plan("F-A", "F-B")
        p = _pipeline(baseline=findings)
        assert p.validate_fix_plan(plan).report_id == p.validate_fix_plan(plan).report_id


# ══════════════════════════════════════════════════════════════════════════════
# 16. Round-trip serialization
# ══════════════════════════════════════════════════════════════════════════════

class TestRoundTrip:
    def test_validation_artifact_round_trip(self):
        a = ValidationArtifact(
            finding_id="F-001", severity="high", severity_weight=8.0,
            category="security", rule_id="SEC-001", file_path="src/app.py",
            start_line=10, fingerprint="fp123", owner="@team",
        )
        assert ValidationArtifact.from_dict(a.to_dict()) == a

    def test_validation_result_round_trip(self):
        r = _result("F-001")
        assert ValidationResult.from_dict(r.to_dict()) == r

    def test_validation_summary_round_trip(self):
        s = ValidationSummary(
            total_validated=5, verified_fixed=3, partially_fixed=1,
            still_present=1, unverifiable=0, regression_count=0,
            risk_reduced_total=24.0, fix_effectiveness_pct=80.0,
        )
        assert ValidationSummary.from_dict(s.to_dict()) == s

    def test_validation_report_round_trip(self):
        results = (_result("F-A"), _result("F-B"))
        summary = _build_summary(list(results))
        report = ValidationReport(
            report_id="rpt-test", scope="all", results=results, summary=summary,
        )
        assert ValidationReport.from_dict(report.to_dict()) == report

    def test_result_with_artifacts_round_trip(self):
        artifact = ValidationArtifact(
            finding_id="F-001", severity="critical", severity_weight=15.0,
            category="security", rule_id="SEC-001",
            file_path="src/auth.py", start_line=5, fingerprint="fp-a1", owner="@sec",
        )
        r = ValidationResult(
            result_id=_result_id("F-001"), finding_id="F-001",
            status=ValidationStatus.VERIFIED_FIXED,
            status_reason="Gone.",
            baseline_artifact=artifact, current_artifact=None,
            risk_score_before=15.0, risk_score_after=0.0,
            attack_path_count_before=2, attack_path_count_after=0,
        )
        assert ValidationResult.from_dict(r.to_dict()) == r

    def test_report_with_evidence_round_trip(self):
        from codecto.intelligence.analysis_provenance import (
            AnalysisEvidence,
            EvidenceRef,
        )
        evidence = AnalysisEvidence.from_refs(
            [EvidenceRef(EvidenceKind.FINDING, "F-001")],
            producer="test",
        )
        summary = ValidationSummary(
            total_validated=0, verified_fixed=0, partially_fixed=0,
            still_present=0, unverifiable=0, regression_count=0,
            risk_reduced_total=0.0, fix_effectiveness_pct=0.0,
        )
        report = ValidationReport(
            report_id="rpt-ev", scope="plan-1",
            results=(), summary=summary, evidence=evidence,
        )
        assert ValidationReport.from_dict(report.to_dict()) == report

    def test_validate_all_report_round_trips(self):
        findings = [_finding("F-A"), _finding("F-B")]
        report = _pipeline(baseline=findings, current=[findings[1]]).validate_all()
        assert ValidationReport.from_dict(report.to_dict()).summary == report.summary


# ══════════════════════════════════════════════════════════════════════════════
# 17. Graceful degradation
# ══════════════════════════════════════════════════════════════════════════════

class TestGracefulDegradation:
    def test_no_optional_inputs_runs(self):
        baseline = [_finding("F-001")]
        report = _pipeline(baseline=baseline, current=[]).validate_all()
        assert isinstance(report, ValidationReport)

    def test_no_risk_reports_still_uses_severity_weight(self):
        baseline = [_finding("F-001", severity=Severity.HIGH)]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.risk_score_before == 8.0

    def test_no_attack_paths_counts_zero(self):
        f = _finding("F-001")
        result = _pipeline(baseline=[f], current=[]).validate_finding("F-001")
        assert result.attack_path_count_before == 0
        assert result.attack_path_count_after == 0

    def test_empty_baseline_and_current_zero_summary(self):
        report = _pipeline().validate_all()
        assert report.summary.total_validated == 0
        assert report.summary.fix_effectiveness_pct == 0.0

    def test_fingerprint_none_no_fallback_crash(self):
        baseline = [_finding("F-001", fingerprint=None)]
        result = _pipeline(baseline=baseline, current=[]).validate_finding("F-001")
        assert result.status == ValidationStatus.VERIFIED_FIXED

    def test_validate_fix_plan_on_empty_pipeline_runs(self):
        plan = _simple_plan("F-001")
        report = _pipeline().validate_fix_plan(plan)
        assert report.summary.unverifiable == 1


# ══════════════════════════════════════════════════════════════════════════════
# 18. Risk score comparison
# ══════════════════════════════════════════════════════════════════════════════

class TestRiskScoreComparison:
    def _mock_rr(self, finding_id: str, weight: float):
        """Build a minimal mock RiskAttributionReport."""
        from codecto.intelligence.risk_attribution_models import RiskRecord
        rec = RiskRecord(
            finding_id=finding_id,
            owner="@team",
            owner_node_id="team:@team",
            severity="high",
            severity_weight=weight,
            reachability_status="not_analyzed",
            reachability_confidence="N/A",
        )
        rr = MagicMock()
        rr.records = (rec,)
        return rr

    def test_risk_report_weight_overrides_severity_weight(self):
        f = _finding("F-001", severity=Severity.HIGH)
        b_rr = self._mock_rr("F-001", 10.0)  # override weight
        result = _pipeline(baseline=[f], current=[], b_rr=b_rr).validate_finding("F-001")
        assert result.risk_score_before == 10.0

    def test_current_risk_used_for_still_present(self):
        f = _finding("F-001", severity=Severity.HIGH)
        c_rr = self._mock_rr("F-001", 5.0)
        result = _pipeline(baseline=[f], current=[f], c_rr=c_rr).validate_finding("F-001")
        assert result.risk_score_after == 5.0

    def test_no_current_rr_falls_back_to_severity_weight(self):
        f = _finding("F-001", severity=Severity.MEDIUM)
        result = _pipeline(baseline=[f], current=[f]).validate_finding("F-001")
        assert result.risk_score_after == 3.0

    def test_risk_reduced_total_uses_report_weights(self):
        f = _finding("F-001", severity=Severity.HIGH)
        b_rr = self._mock_rr("F-001", 20.0)
        report = _pipeline(baseline=[f], current=[], b_rr=b_rr).validate_all()
        assert report.summary.risk_reduced_total == 20.0

    def test_risk_reduced_zero_when_severity_unchanged(self):
        f = _finding("F-001", severity=Severity.HIGH)
        b_rr = self._mock_rr("F-001", 8.0)
        c_rr = self._mock_rr("F-001", 8.0)
        report = _pipeline(baseline=[f], current=[f], b_rr=b_rr, c_rr=c_rr).validate_all()
        assert report.summary.risk_reduced_total == 0.0
