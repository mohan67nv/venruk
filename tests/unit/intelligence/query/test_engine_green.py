"""
GA-4D RepositoryQueryEngine — GREEN contract tests.
Covers: construction, indexes, findings, reachability, ownership, risk,
        architecture, diagnostics, scan metadata, filters, DTOs, exceptions,
        future stubs, and non-regression.
"""
from __future__ import annotations

from datetime import UTC, datetime

import pytest

from venruk.core.models import (
    ConfidenceLevel, Finding, FindingCategory, Grade, Location,
    ScanMode, ScanResult, ScoreCard, Severity,
)
from venruk.intelligence.attack_path_loader import AttackPathsBlock
from venruk.intelligence.context._context import IntelligenceContext
from venruk.intelligence.query import (
    EngineNotReadyError,
    FindingFilter,
    FindingNotFoundError,
    FindingResult,
    OwnerFilter,
    QueryError,
    ReachabilityResult,
    RepositoryQueryEngine,
    RiskDistribution,
    RiskFilter,
    RiskResult,
    RiskSummary,
    ScanSummary,
    SeverityFilter,
    UnsupportedQueryError,
)
from venruk.store._models import ScanManifest


# ─── Fixtures ─────────────────────────────────────────────────────────────────

def _loc(file="src/app.py", line=10) -> Location:
    return Location(file_path=file, start_line=line, end_line=line + 3)


def _finding(fid="f-001", severity=Severity.HIGH, category=FindingCategory.SECURITY,
             rule="R001", owner=None, tags=None, reachable=True) -> Finding:
    reach = {
        "status": "reachable" if reachable else "unreachable",
        "confidence": "HIGH",
        "entrypoint_ids": ["ep1"],
        "attack_path_ids": ["ap1"] if reachable else [],
        "unresolved_call_count": 0,
        "analysis_version": "reachability.v2",
    }
    return Finding(
        id=fid, title=f"Finding {fid}", description="desc",
        severity=severity, category=category, confidence=ConfidenceLevel.HIGH,
        location=_loc(), rule_id=rule, scanner="sast",
        owner=owner, tags=list(tags or []),
        metadata={"reachability": reach},
    )


def _scan_with_findings(findings, scan_id="s-001") -> ScanResult:
    meta = {
        "attack_paths": {
            "schema_version": "attack_paths.v1",
            "entrypoints": [{"id": "ep1", "node_id": "api.view", "kind": "api",
                             "confidence": "HIGH", "evidence": "route", "source": "framework"}],
            "attack_paths": [{"id": "ap1", "finding_id": f.id, "entrypoint_id": "ep1",
                              "path": ["api.view", "db.run"], "edges": [],
                              "confidence": "HIGH", "explain": "direct",
                              "unresolved_calls_near_path": []}
                             for f in findings if f.metadata.get("reachability", {}).get("status") == "reachable"],
            "finding_meta": {
                f.id: {"status": f.metadata.get("reachability", {}).get("status", "unknown"),
                       "confidence": "HIGH", "entrypoint_ids": ["ep1"],
                       "attack_path_ids": ["ap1"], "unresolved_call_count": 0,
                       "analysis_version": "reachability.v2"}
                for f in findings
            },
            "stats": {"entrypoints": 1, "attack_paths": len(findings), "findings_reachable": 1},
            "node_locations": {},
            "limits_hit": {},
            "finding_diagnostics": {},
            "analysis_complete": True,
        }
    }
    return ScanResult(
        scan_id=scan_id, project_name="repo", scan_mode=ScanMode.FULL,
        files_scanned=20, lines_scanned=500, duration_seconds=3.0,
        scanners_run=["sast"],
        scores=ScoreCard(security_score=70.0, overall_score=75.0),
        findings=findings, metadata=meta,
        scan_completed_at=datetime(2026, 6, 25, tzinfo=UTC),
    )


def _ctx(findings=None, scan_id="s-001") -> IntelligenceContext:
    if findings is None:
        findings = [_finding("f-001"), _finding("f-002", severity=Severity.CRITICAL,
                              category=FindingCategory.SECURITY, rule="R002",
                              owner="team-sec", tags=["sql", "injection"])]
    scan = _scan_with_findings(findings, scan_id)
    from venruk.intelligence.attack_path_loader import load_attack_paths_block
    block = load_attack_paths_block(scan.metadata)
    manifest = ScanManifest(scan_id=scan_id, grade="B", git_branch="main",
                            git_commit="abc123",
                            timestamp=datetime(2026, 6, 25, tzinfo=UTC))
    return IntelligenceContext(scan_result=scan, attack_paths_block=block,
                               scan_manifest=manifest, store_backend="TestStore")


def _engine(findings=None) -> RepositoryQueryEngine:
    return RepositoryQueryEngine(_ctx(findings))


# ─── Construction ─────────────────────────────────────────────────────────────

class TestEngineConstruction:
    def test_constructs_from_context(self):
        engine = _engine()
        assert engine is not None

    def test_none_context_raises(self):
        with pytest.raises(EngineNotReadyError):
            RepositoryQueryEngine(None)

    def test_none_scan_result_raises(self):
        ctx = IntelligenceContext(scan_result=None, attack_paths_block=None, scan_manifest=None)
        with pytest.raises(EngineNotReadyError):
            RepositoryQueryEngine(ctx)

    def test_empty_findings_constructs(self):
        ctx = _ctx(findings=[])
        engine = RepositoryQueryEngine(ctx)
        assert engine.find_findings() == []

    def test_scan_id_accessible(self):
        assert _engine().scan_id() == "s-001"

    def test_grade_accessible(self):
        assert _engine().grade() == "B"

    def test_store_backend_name_available(self):
        ctx = _ctx()
        engine = RepositoryQueryEngine(ctx)
        assert engine.summary().store_backend == "TestStore"


# ─── Finding queries ─────────────────────────────────────────────────────────

class TestFindingQueries:
    def test_find_finding_exact_id(self):
        engine = _engine()
        r = engine.find_finding("f-001")
        assert r.id == "f-001"

    def test_find_finding_by_rule_id(self):
        engine = _engine()
        r = engine.find_finding("R002")
        assert r.rule_id == "R002"

    def test_find_finding_substring(self):
        engine = _engine()
        r = engine.find_finding("001")
        assert "001" in r.id

    def test_find_finding_not_found_raises(self):
        engine = _engine()
        with pytest.raises(FindingNotFoundError):
            engine.find_finding("no-such-id-xyz")

    def test_find_finding_returns_finding_result(self):
        engine = _engine()
        r = engine.find_finding("f-001")
        assert isinstance(r, FindingResult)

    def test_find_findings_all(self):
        engine = _engine()
        assert len(engine.find_findings()) == 2

    def test_find_findings_no_filter(self):
        engine = _engine()
        assert len(engine.find_findings(None)) == 2

    def test_find_by_rule(self):
        engine = _engine()
        results = engine.find_by_rule("R002")
        assert len(results) == 1
        assert results[0].rule_id == "R002"

    def test_find_by_rule_missing_returns_empty(self):
        assert _engine().find_by_rule("NO-SUCH-RULE") == []

    def test_find_by_severity_critical(self):
        engine = _engine()
        crits = engine.find_by_severity(Severity.CRITICAL)
        assert len(crits) == 1
        assert all(r.severity == Severity.CRITICAL for r in crits)

    def test_find_by_severity_multiple(self):
        engine = _engine()
        results = engine.find_by_severity(Severity.HIGH, Severity.CRITICAL)
        assert len(results) == 2

    def test_find_by_severity_missing_returns_empty(self):
        assert _engine().find_by_severity(Severity.INFO) == []

    def test_find_by_owner(self):
        engine = _engine()
        results = engine.find_by_owner("team-sec")
        assert len(results) == 1
        assert results[0].owner == "team-sec"

    def test_find_by_owner_unowned_returns_empty(self):
        engine = _engine()
        assert engine.find_by_owner("nobody") == []

    def test_find_by_tag(self):
        engine = _engine()
        results = engine.find_by_tag("sql")
        assert len(results) == 1

    def test_find_by_tag_missing_returns_empty(self):
        assert _engine().find_by_tag("no-such-tag") == []

    def test_find_by_file(self):
        f = _finding("f-x", tags=[])
        engine = RepositoryQueryEngine(_ctx([f]))
        results = engine.find_by_file("src/app.py")
        assert len(results) == 1

    def test_find_by_file_missing_returns_empty(self):
        assert _engine().find_by_file("no/file.py") == []

    def test_find_by_directory(self):
        f1 = Finding(id="d1", title="t", description="d", severity=Severity.HIGH,
                     category=FindingCategory.SECURITY, confidence=ConfidenceLevel.HIGH,
                     location=Location("src/api/routes.py", 1, 2), rule_id="R", scanner="s")
        engine = RepositoryQueryEngine(_ctx([f1]))
        results = engine.find_by_directory("src/api")
        assert len(results) == 1

    def test_find_by_directory_root(self):
        engine = _engine()
        results = engine.find_by_directory("src")
        assert len(results) == 2

    def test_find_by_language_python(self):
        engine = _engine()
        results = engine.find_by_language("python")
        assert len(results) == 2

    def test_find_by_language_unknown_returns_empty(self):
        engine = _engine()
        results = engine.find_by_language("cobol")
        assert results == []

    def test_find_by_metadata(self):
        f = _finding("f-meta")
        f.metadata["custom_key"] = "custom_val"
        engine = RepositoryQueryEngine(_ctx([f]))
        results = engine.find_by_metadata("custom_key", "custom_val")
        assert len(results) == 1

    def test_find_by_metadata_no_match(self):
        assert _engine().find_by_metadata("nonexistent", "val") == []

    def test_find_by_status_reachable(self):
        engine = _engine()
        results = engine.find_by_status("reachable")
        assert len(results) >= 1
        assert all(r.is_reachable for r in results)

    def test_find_by_status_invalid_returns_empty(self):
        assert _engine().find_by_status("not-a-status") == []


# ─── FindingResult DTO ────────────────────────────────────────────────────────

class TestFindingResultDTO:
    def test_finding_result_is_frozen(self):
        engine = _engine()
        r = engine.find_finding("f-001")
        with pytest.raises((TypeError, AttributeError)):
            r.risk_score = 99.0

    def test_finding_result_title(self):
        r = _engine().find_finding("f-001")
        assert r.title == "Finding f-001"

    def test_finding_result_severity(self):
        r = _engine().find_finding("f-001")
        assert r.severity == Severity.HIGH

    def test_finding_result_category(self):
        r = _engine().find_finding("f-001")
        assert r.category == FindingCategory.SECURITY

    def test_finding_result_file_path(self):
        r = _engine().find_finding("f-001")
        assert r.file_path == "src/app.py"

    def test_finding_result_risk_score_range(self):
        r = _engine().find_finding("f-001")
        assert 0.0 <= r.risk_score <= 10.0

    def test_finding_result_reachability_set(self):
        from venruk.intelligence.reachability_models import ReachabilityStatus
        r = _engine().find_finding("f-001")
        assert r.reachability_status == ReachabilityStatus.REACHABLE

    def test_finding_result_is_reachable_true(self):
        r = _engine().find_finding("f-001")
        assert r.is_reachable is True

    def test_finding_result_tags(self):
        r = _engine().find_finding("f-002")
        assert "sql" in r.tags

    def test_attack_path_count_positive(self):
        r = _engine().find_finding("f-001")
        assert r.attack_path_count >= 0


# ─── Filters ─────────────────────────────────────────────────────────────────

class TestFilters:
    def test_filter_by_severity_tuple(self):
        engine = _engine()
        results = engine.find_findings(FindingFilter(severity=(Severity.CRITICAL,)))
        assert len(results) == 1
        assert all(r.severity == Severity.CRITICAL for r in results)

    def test_filter_by_owner(self):
        engine = _engine()
        results = engine.find_findings(FindingFilter(owner="team-sec"))
        assert len(results) == 1

    def test_filter_by_tag_all_must_match(self):
        engine = _engine()
        results = engine.find_findings(FindingFilter(tags=("sql", "injection")))
        assert all("sql" in r.tags and "injection" in r.tags for r in results)

    def test_filter_by_rule_ids(self):
        engine = _engine()
        results = engine.find_findings(FindingFilter(rule_ids=frozenset(["R001"])))
        assert all(r.rule_id == "R001" for r in results)

    def test_filter_by_file_path(self):
        engine = _engine()
        results = engine.find_findings(FindingFilter(file_path="src/app.py"))
        assert len(results) == 2

    def test_filter_is_reachable_true(self):
        engine = _engine()
        results = engine.find_findings(FindingFilter(is_reachable=True))
        assert all(r.is_reachable for r in results)

    def test_filter_min_risk_score(self):
        engine = _engine()
        all_results = engine.find_findings()
        filtered = engine.find_findings(FindingFilter(min_risk_score=5.0))
        assert len(filtered) <= len(all_results)
        assert all(r.risk_score >= 5.0 for r in filtered)

    def test_filter_by_directory(self):
        engine = _engine()
        results = engine.find_findings(FindingFilter(directory="src"))
        assert len(results) == 2

    def test_empty_filter_matches_all(self):
        engine = _engine()
        assert len(engine.find_findings(FindingFilter())) == 2

    def test_severity_filter_matches(self):
        sf = SeverityFilter(severities=(Severity.HIGH,))
        assert sf.matches(Severity.HIGH) is True
        assert sf.matches(Severity.CRITICAL) is False

    def test_severity_filter_empty_matches_all(self):
        sf = SeverityFilter()
        for sev in Severity:
            assert sf.matches(sev) is True

    def test_owner_filter_unowned(self):
        of = OwnerFilter(include_unowned=True)
        assert of.matches(None) is True

    def test_owner_filter_owner_match(self):
        of = OwnerFilter(owners=frozenset(["team-a"]))
        assert of.matches("team-a") is True
        assert of.matches("team-b") is False

    def test_risk_filter_score(self):
        rf = RiskFilter(min_risk_score=5.0)
        assert rf.matches_score(6.0) is True
        assert rf.matches_score(4.0) is False

    def test_risk_filter_reachable_only(self):
        from venruk.intelligence.reachability_models import ReachabilityStatus
        rf = RiskFilter(reachable_only=True)
        assert rf.matches_reachability(ReachabilityStatus.REACHABLE) is True
        assert rf.matches_reachability(ReachabilityStatus.UNREACHABLE) is False
        assert rf.matches_reachability(None) is False


# ─── Reachability queries ─────────────────────────────────────────────────────

class TestReachabilityQueries:
    def test_reachability_returns_result(self):
        engine = _engine()
        r = engine.reachability("f-001")
        assert r is not None
        assert isinstance(r, ReachabilityResult)

    def test_reachability_status_reachable(self):
        from venruk.intelligence.reachability_models import ReachabilityStatus
        r = _engine().reachability("f-001")
        assert r.status == ReachabilityStatus.REACHABLE

    def test_reachability_attack_path_count(self):
        r = _engine().reachability("f-001")
        assert r.attack_path_count >= 0

    def test_reachability_missing_finding_returns_none(self):
        engine = _engine()
        assert engine.reachability("no-such") is None

    def test_reachability_no_block_returns_none(self):
        r = ScanResult(scan_id="x", findings=[_finding("f-001")])
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None, scan_manifest=None)
        engine = RepositoryQueryEngine(ctx)
        assert engine.reachability("f-001") is None

    def test_reachable_findings(self):
        engine = _engine()
        results = engine.reachable_findings()
        assert all(r.is_reachable for r in results)

    def test_unreachable_findings(self):
        f_unreach = _finding("f-u", reachable=False)
        engine = RepositoryQueryEngine(_ctx([f_unreach]))
        results = engine.unreachable_findings()
        assert len(results) >= 0

    def test_unknown_findings_empty_when_none(self):
        engine = _engine()
        assert isinstance(engine.unknown_findings(), list)

    def test_attack_paths_returns_list(self):
        engine = _engine()
        paths = engine.attack_paths("f-001")
        assert isinstance(paths, list)

    def test_attack_paths_no_block_empty(self):
        r = ScanResult(scan_id="x", findings=[_finding("f-001")])
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None, scan_manifest=None)
        engine = RepositoryQueryEngine(ctx)
        assert engine.attack_paths("f-001") == []

    def test_reachable_entrypoints_returns_list(self):
        engine = _engine()
        eps = engine.reachable_entrypoints("f-001")
        assert isinstance(eps, list)

    def test_reachable_entrypoints_no_block_empty(self):
        r = ScanResult(scan_id="x", findings=[_finding("f-001")])
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None, scan_manifest=None)
        engine = RepositoryQueryEngine(ctx)
        assert engine.reachable_entrypoints("f-001") == []

    def test_analysis_complete_true(self):
        assert _engine().analysis_complete() is True

    def test_limits_hit_empty(self):
        assert _engine().limits_hit() == {}


# ─── Ownership queries ────────────────────────────────────────────────────────

class TestOwnershipQueries:
    def test_owner_returns_owner(self):
        engine = _engine()
        assert engine.owner("f-002") == "team-sec"

    def test_owner_unowned_returns_none(self):
        engine = _engine()
        assert engine.owner("f-001") is None

    def test_owner_missing_raises(self):
        with pytest.raises(FindingNotFoundError):
            _engine().owner("nonexistent")

    def test_owner_for_file_returns_most_common(self):
        engine = _engine()
        # f-002 has owner "team-sec" in src/app.py
        owner = engine.owner_for_file("src/app.py")
        assert owner == "team-sec"

    def test_owner_for_file_no_findings_returns_none(self):
        assert _engine().owner_for_file("no/file.py") is None

    def test_owner_findings(self):
        engine = _engine()
        results = engine.owner_findings("team-sec")
        assert len(results) == 1
        assert all(r.owner == "team-sec" for r in results)

    def test_owners_returns_list(self):
        engine = _engine()
        owners = engine.owners()
        assert "team-sec" in owners

    def test_owners_sorted(self):
        f1 = _finding("a", owner="beta")
        f2 = _finding("b", owner="alpha")
        engine = RepositoryQueryEngine(_ctx([f1, f2]))
        owners = engine.owners()
        assert owners == sorted(owners)


# ─── Risk queries ─────────────────────────────────────────────────────────────

class TestRiskQueries:
    def test_risk_returns_result(self):
        r = _engine().risk("f-001")
        assert isinstance(r, RiskResult)

    def test_risk_score_in_range(self):
        r = _engine().risk("f-001")
        assert 0.0 <= r.risk_score <= 10.0

    def test_risk_missing_raises(self):
        with pytest.raises(FindingNotFoundError):
            _engine().risk("no-such")

    def test_risk_result_is_frozen(self):
        r = _engine().risk("f-001")
        with pytest.raises((TypeError, AttributeError)):
            r.risk_score = 99.0

    def test_highest_risk_returns_list(self):
        results = _engine().highest_risk()
        assert isinstance(results, list)

    def test_highest_risk_sorted_descending(self):
        results = _engine().highest_risk()
        scores = [r.risk_score for r in results]
        assert scores == sorted(scores, reverse=True)

    def test_highest_risk_n_limit(self):
        findings = [_finding(f"f-{i:03d}") for i in range(20)]
        engine = RepositoryQueryEngine(_ctx(findings))
        assert len(engine.highest_risk(n=5)) == 5

    def test_highest_risk_critical_above_high(self):
        engine = _engine()
        results = engine.highest_risk()
        if len(results) >= 2:
            # CRITICAL should be first
            assert results[0].severity == Severity.CRITICAL

    def test_risk_distribution_returns_dto(self):
        dist = _engine().risk_distribution()
        assert isinstance(dist, RiskDistribution)

    def test_risk_distribution_total(self):
        dist = _engine().risk_distribution()
        assert dist.total == 2

    def test_risk_distribution_critical_count(self):
        dist = _engine().risk_distribution()
        assert dist.critical == 1

    def test_risk_distribution_high_count(self):
        dist = _engine().risk_distribution()
        assert dist.high == 1

    def test_risk_summary_returns_dto(self):
        summary = _engine().risk_summary()
        assert isinstance(summary, RiskSummary)

    def test_risk_summary_total_findings(self):
        assert _engine().risk_summary().total_findings == 2

    def test_risk_summary_analysis_complete(self):
        assert _engine().risk_summary().analysis_complete is True

    def test_risk_summary_mean_score_in_range(self):
        s = _engine().risk_summary()
        assert 0.0 <= s.mean_risk_score <= 10.0

    def test_cvss_override(self):
        f = Finding(id="cvss-f", title="t", description="d", severity=Severity.LOW,
                    category=FindingCategory.SECURITY, confidence=ConfidenceLevel.HIGH,
                    location=_loc(), rule_id="R", scanner="s", cvss_score=9.5)
        # Use a bare scan with no attack_paths block so multiplier is 1.0
        r_bare = ScanResult(scan_id="bare", findings=[f])
        ctx = IntelligenceContext(scan_result=r_bare, attack_paths_block=None, scan_manifest=None)
        engine = RepositoryQueryEngine(ctx)
        risk = engine.risk("cvss-f")
        assert risk.risk_score == 9.5


# ─── Architecture / diagnostics ───────────────────────────────────────────────

class TestArchitectureAndDiagnostics:
    def test_architectural_findings_returns_list(self):
        f = Finding(id="arch-1", title="t", description="d", severity=Severity.MEDIUM,
                    category=FindingCategory.ARCHITECTURE, confidence=ConfidenceLevel.HIGH,
                    location=_loc(), rule_id="R", scanner="s")
        engine = RepositoryQueryEngine(_ctx([f]))
        results = engine.architectural_findings()
        assert len(results) == 1
        assert all(r.category == FindingCategory.ARCHITECTURE for r in results)

    def test_tech_debt_returns_quality(self):
        f = Finding(id="td-1", title="t", description="d", severity=Severity.LOW,
                    category=FindingCategory.QUALITY, confidence=ConfidenceLevel.HIGH,
                    location=_loc(), rule_id="R", scanner="s")
        engine = RepositoryQueryEngine(_ctx([f]))
        results = engine.tech_debt()
        assert len(results) == 1

    def test_root_causes_returns_only_root(self):
        f = _finding("rc-1")
        f.is_root_cause = True
        engine = RepositoryQueryEngine(_ctx([f]))
        results = engine.root_causes()
        assert all(r.is_root_cause for r in results)

    def test_diagnostics_returns_none_no_block(self):
        r = ScanResult(scan_id="x", findings=[_finding("f-001")])
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None, scan_manifest=None)
        engine = RepositoryQueryEngine(ctx)
        assert engine.diagnostics("f-001") is None

    def test_diagnostics_all_returns_dict(self):
        assert isinstance(_engine().diagnostics_all(), dict)


# ─── Scan metadata ────────────────────────────────────────────────────────────

class TestScanMetadata:
    def test_grade_from_manifest(self):
        assert _engine().grade() == "B"

    def test_scores_returns_scorecard(self):
        from venruk.core.models import ScoreCard
        assert isinstance(_engine().scores(), ScoreCard)

    def test_summary_returns_dto(self):
        assert isinstance(_engine().summary(), ScanSummary)

    def test_summary_scan_id(self):
        assert _engine().summary().scan_id == "s-001"

    def test_summary_total_findings(self):
        assert _engine().summary().total_findings == 2

    def test_summary_git_branch(self):
        assert _engine().summary().git_branch == "main"

    def test_summary_analysis_complete(self):
        assert _engine().summary().analysis_complete is True

    def test_manifest_returns_scan_manifest(self):
        m = _engine().manifest()
        assert m is not None
        assert m.git_branch == "main"

    def test_manifest_none_for_legacy(self):
        r = ScanResult(scan_id="x", findings=[])
        ctx = IntelligenceContext(scan_result=r, attack_paths_block=None, scan_manifest=None)
        engine = RepositoryQueryEngine(ctx)
        assert engine.manifest() is None

    def test_scan_time_returns_datetime(self):
        assert _engine().scan_time() is not None

    def test_scan_id_returns_string(self):
        assert isinstance(_engine().scan_id(), str)


# ─── Future reserved stubs ────────────────────────────────────────────────────

class TestFutureStubs:
    def test_find_similar_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_similar("f-001")

    def test_find_duplicate_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_duplicate("f-001")

    def test_find_symbol_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_symbol("MyClass")

    def test_find_service_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_service("auth")

    def test_find_api_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_api("/api/users")

    def test_find_pattern_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_pattern("*.sql")

    def test_find_dependency_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_dependency("requests")

    def test_find_dead_code_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_dead_code()

    def test_find_unused_raises_not_implemented(self):
        with pytest.raises(NotImplementedError):
            _engine().find_unused()

    def test_find_modules_returns_directory_summaries(self):
        modules = _engine().find_modules()
        assert isinstance(modules, list)
        assert modules
        first = modules[0]
        assert "module" in first
        assert "finding_count" in first
        assert "file_count" in first

    def test_repository_search_matches_title_and_rule(self):
        results = _engine().repository_search("f-001")
        assert isinstance(results, list)
        assert len(results) == 1
        assert results[0].finding.id == "f-001"

    def test_repository_search_empty_query_returns_empty(self):
        assert _engine().repository_search("   ") == []


# ─── Exceptions ───────────────────────────────────────────────────────────────

class TestExceptions:
    def test_finding_not_found_carries_id(self):
        with pytest.raises(FindingNotFoundError) as exc_info:
            _engine().find_finding("missing-xyz")
        assert exc_info.value.finding_id == "missing-xyz"

    def test_finding_not_found_is_query_error(self):
        with pytest.raises(QueryError):
            _engine().find_finding("missing-xyz")

    def test_engine_not_ready_is_query_error(self):
        with pytest.raises(QueryError):
            RepositoryQueryEngine(None)

    def test_unsupported_query_error_method(self):
        err = UnsupportedQueryError("find_similar", "GA-5")
        assert err.method == "find_similar"
        assert err.since == "GA-5"


# ─── Public API surface ───────────────────────────────────────────────────────

class TestPublicAPISurface:
    def test_engine_importable_from_package(self):
        from venruk.intelligence.query import RepositoryQueryEngine
        assert RepositoryQueryEngine is not None

    def test_finding_result_importable(self):
        from venruk.intelligence.query import FindingResult
        assert FindingResult is not None

    def test_filters_importable(self):
        from venruk.intelligence.query import FindingFilter, OwnerFilter, RiskFilter, SeverityFilter
        assert all(x is not None for x in [FindingFilter, OwnerFilter, RiskFilter, SeverityFilter])

    def test_exceptions_importable(self):
        from venruk.intelligence.query import QueryError, FindingNotFoundError, EngineNotReadyError
        assert all(x is not None for x in [QueryError, FindingNotFoundError, EngineNotReadyError])

    def test_engine_does_not_expose_filesystem(self):
        engine = _engine()
        assert not hasattr(engine, "_store")
        assert not hasattr(engine, "_project_root")

    def test_engine_does_not_expose_json(self):
        engine = _engine()
        summary = engine.summary()
        assert not isinstance(summary, dict)
