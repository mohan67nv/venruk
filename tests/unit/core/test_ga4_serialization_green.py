"""
GA-4 Foundation — Serialization GREEN Tests (Part 1 of 2).

Comprehensive contract tests for Finding serialization.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from venruk.core.models import (
    AIStatus,
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Grade,
    Location,
    ScanMode,
    ScanResult,
    ScoreCard,
    Severity,
)
from venruk.core.versions import (
    ATTACK_PATHS_V1,
    FINDING_V1,
    REACHABILITY_V2,
    RISK_ATTRIBUTION_V1,
    SCAN_RESULT_V1,
    SUPPORTED_FINDING_VERSIONS,
    SUPPORTED_SCAN_RESULT_VERSIONS,
    CURRENT_INTELLIGENCE_SCHEMA,
)
from venruk.core.serialization import (
    current_schema_version,
    is_supported_version,
    validate_finding_schema,
    validate_scan_schema,
    check_round_trip,
)


# ─── helpers ──────────────────────────────────────────────────────────────────

def _loc(path="src/app.py", line=10) -> Location:
    return Location(
        file_path=path, start_line=line, end_line=line + 3,
        start_col=4, end_col=40, snippet="x = eval(user_input)",
    )


def _finding(fid="f-001", **kw) -> Finding:
    defaults = dict(
        id=fid, title="SQL Injection", description="Unsanitised input",
        severity=Severity.CRITICAL, category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH, location=_loc(),
        rule_id="CC-SEC-001", scanner="sast",
        cwe_id="CWE-89", owasp_id="A03:2021",
        fix_suggestion="Use parameterised queries",
        fix_diff="--- a\n+++ b\n@@ -1 +1 @@\n-bad\n+good",
        effort_minutes=30,
        references=["https://owasp.org/A03"],
        tags=["injection", "sql"],
        metadata={"reachability": {"status": "REACHABLE", "confidence": "HIGH"}, "custom": 42},
        ai_status=None, ai_confidence=None, ai_reasoning=None,
        is_root_cause=False, related_findings=[],
        owner="team-platform", fingerprint=None,
        timestamp=datetime(2026, 6, 25, 0, 0, 0, tzinfo=UTC),
    )
    defaults.update(kw)
    return Finding(**defaults)


def _scan(with_findings=True, with_metadata=True) -> ScanResult:
    findings = [_finding()] if with_findings else []
    return ScanResult(
        scan_id="abc12345", project_name="test-project",
        scan_mode=ScanMode.FULL, profile="security",
        files_scanned=100, lines_scanned=5000,
        languages_detected=["Python"], frameworks_detected=["FastAPI"],
        scanners_run=["sast", "secrets"],
        findings=findings,
        scores=ScoreCard(
            security_score=72.5, quality_score=85.0,
            maintainability_score=80.0, architecture_score=90.0,
            compliance_score=65.0, overall_score=78.5,
        ),
        duration_seconds=12.34,
        metadata={"attack_paths": {"schema_version": ATTACK_PATHS_V1, "entrypoints": []}} if with_metadata else {},
        scan_started_at=datetime(2026, 6, 25, 0, 0, 0, tzinfo=UTC),
        scan_completed_at=datetime(2026, 6, 25, 0, 0, 12, tzinfo=UTC),
    )


# ─── Finding.to_dict() completeness ──────────────────────────────────────────

class TestFindingToDictComplete:
    def test_schema_version_present(self):
        assert _finding().to_dict()["schema_version"] == FINDING_V1

    def test_metadata_included(self):
        d = _finding().to_dict()
        assert "metadata" in d
        assert d["metadata"]["reachability"]["status"] == "REACHABLE"
        assert d["metadata"]["custom"] == 42

    def test_tags_included(self):
        d = _finding().to_dict()
        assert "tags" in d
        assert d["tags"] == ["injection", "sql"]

    def test_fix_diff_included(self):
        d = _finding().to_dict()
        assert "fix_diff" in d
        assert "bad" in d["fix_diff"]

    def test_effort_minutes_included(self):
        assert _finding().to_dict()["effort_minutes"] == 30

    def test_timestamp_included(self):
        d = _finding().to_dict()
        assert "timestamp" in d
        assert "2026-06-25" in d["timestamp"]

    def test_location_has_start_col_end_col(self):
        loc = _finding().to_dict()["location"]
        assert loc["start_col"] == 4
        assert loc["end_col"] == 40

    def test_location_has_snippet(self):
        assert _finding().to_dict()["location"]["snippet"] == "x = eval(user_input)"

    def test_all_required_fields_present(self):
        d = _finding().to_dict()
        required = {"id", "title", "description", "severity", "category",
                    "confidence", "location", "rule_id", "scanner"}
        missing = required - set(d.keys())
        assert not missing, f"Missing required fields: {missing}"

    def test_empty_metadata_serializes_as_empty_dict(self):
        f = _finding(metadata={})
        assert f.to_dict()["metadata"] == {}

    def test_empty_tags_serializes_as_empty_list(self):
        f = _finding(tags=[])
        assert f.to_dict()["tags"] == []

    def test_null_fix_diff_serializes_as_none(self):
        f = _finding(fix_diff=None)
        assert f.to_dict()["fix_diff"] is None

    def test_ai_status_serialized_as_value(self):
        f = _finding(ai_status=AIStatus.CONFIRMED)
        assert f.to_dict()["ai_status"] == "CONFIRMED"

    def test_ai_status_none_serialized_as_none(self):
        assert _finding(ai_status=None).to_dict()["ai_status"] is None

    def test_is_json_serializable(self):
        d = _finding().to_dict()
        json_str = json.dumps(d)
        assert json.loads(json_str)["id"] == "f-001"


# ─── Finding.from_dict() round-trip ──────────────────────────────────────────

class TestFindingFromDictRoundTrip:
    def test_id_survives(self):
        f = _finding("unique-id-xyz")
        assert Finding.from_dict(f.to_dict()).id == "unique-id-xyz"

    def test_title_survives(self):
        assert Finding.from_dict(_finding().to_dict()).title == "SQL Injection"

    def test_severity_survives(self):
        assert Finding.from_dict(_finding().to_dict()).severity == Severity.CRITICAL

    def test_category_survives(self):
        assert Finding.from_dict(_finding().to_dict()).category == FindingCategory.SECURITY

    def test_confidence_survives(self):
        assert Finding.from_dict(_finding().to_dict()).confidence == ConfidenceLevel.HIGH

    def test_location_file_path_survives(self):
        assert Finding.from_dict(_finding().to_dict()).location.file_path == "src/app.py"

    def test_location_start_line_survives(self):
        assert Finding.from_dict(_finding().to_dict()).location.start_line == 10

    def test_location_end_line_survives(self):
        assert Finding.from_dict(_finding().to_dict()).location.end_line == 13

    def test_location_start_col_survives(self):
        assert Finding.from_dict(_finding().to_dict()).location.start_col == 4

    def test_location_end_col_survives(self):
        assert Finding.from_dict(_finding().to_dict()).location.end_col == 40

    def test_location_snippet_survives(self):
        assert Finding.from_dict(_finding().to_dict()).location.snippet == "x = eval(user_input)"

    def test_metadata_survives(self):
        restored = Finding.from_dict(_finding().to_dict())
        assert restored.metadata["reachability"]["status"] == "REACHABLE"
        assert restored.metadata["custom"] == 42

    def test_tags_survive(self):
        assert Finding.from_dict(_finding().to_dict()).tags == ["injection", "sql"]

    def test_fix_diff_survives(self):
        restored = Finding.from_dict(_finding().to_dict())
        assert "bad" in restored.fix_diff

    def test_effort_minutes_survives(self):
        assert Finding.from_dict(_finding().to_dict()).effort_minutes == 30

    def test_timestamp_survives(self):
        restored = Finding.from_dict(_finding().to_dict())
        assert restored.timestamp.year == 2026
        assert restored.timestamp.month == 6
        assert restored.timestamp.day == 25

    def test_fingerprint_survives(self):
        f = _finding()
        assert Finding.from_dict(f.to_dict()).fingerprint == f.fingerprint

    def test_cwe_id_survives(self):
        assert Finding.from_dict(_finding().to_dict()).cwe_id == "CWE-89"

    def test_owasp_id_survives(self):
        assert Finding.from_dict(_finding().to_dict()).owasp_id == "A03:2021"

    def test_owner_survives(self):
        assert Finding.from_dict(_finding().to_dict()).owner == "team-platform"

    def test_references_survive(self):
        assert Finding.from_dict(_finding().to_dict()).references == ["https://owasp.org/A03"]

    def test_rule_id_survives(self):
        assert Finding.from_dict(_finding().to_dict()).rule_id == "CC-SEC-001"

    def test_scanner_survives(self):
        assert Finding.from_dict(_finding().to_dict()).scanner == "sast"

    def test_ai_status_survives(self):
        f = _finding(ai_status=AIStatus.CONFIRMED, ai_confidence=0.9, ai_reasoning="yes")
        restored = Finding.from_dict(f.to_dict())
        assert restored.ai_status == AIStatus.CONFIRMED
        assert restored.ai_confidence == 0.9
        assert restored.ai_reasoning == "yes"

    def test_is_root_cause_survives(self):
        f = _finding(is_root_cause=True, related_findings=["x", "y"])
        restored = Finding.from_dict(f.to_dict())
        assert restored.is_root_cause is True
        assert restored.related_findings == ["x", "y"]

    def test_json_round_trip(self):
        f = _finding()
        json_str = json.dumps(f.to_dict())
        restored = Finding.from_dict(json.loads(json_str))
        assert restored.id == f.id
        assert restored.metadata["custom"] == 42

    def test_unknown_future_fields_ignored(self):
        d = _finding().to_dict()
        d["future_field_v99"] = {"nested": "value"}
        restored = Finding.from_dict(d)
        assert restored.id == "f-001"

    def test_missing_optional_fields_use_defaults(self):
        f = _finding()
        d = f.to_dict()
        for k in ("cwe_id", "owasp_id", "cvss_score", "fix_suggestion",
                  "fix_diff", "effort_minutes", "tags", "metadata",
                  "ai_status", "ai_confidence", "ai_reasoning", "owner",
                  "references", "is_root_cause", "related_findings",
                  "timestamp", "fingerprint"):
            d.pop(k, None)
        restored = Finding.from_dict(d)
        assert restored.metadata == {}
        assert restored.tags == []
        assert restored.fix_diff is None
        assert restored.effort_minutes is None
        assert restored.cwe_id is None

    def test_legacy_location_file_path_key_accepted(self):
        """Old cache.py used 'file_path' inside location dict — still loadable."""
        d = _finding().to_dict()
        d["location"]["file_path"] = d["location"].pop("file")
        restored = Finding.from_dict(d)
        assert restored.location.file_path == "src/app.py"

    def test_all_severity_values_round_trip(self):
        for sev in Severity:
            f = _finding(severity=sev)
            assert Finding.from_dict(f.to_dict()).severity == sev

    def test_all_category_values_round_trip(self):
        for cat in FindingCategory:
            f = _finding(category=cat)
            assert Finding.from_dict(f.to_dict()).category == cat

    def test_all_confidence_values_round_trip(self):
        for conf in ConfidenceLevel:
            f = _finding(confidence=conf)
            assert Finding.from_dict(f.to_dict()).confidence == conf

    def test_reachability_metadata_round_trip(self):
        """The reachability sub-block (written by ReachabilityAnalyzer) survives."""
        reach = {
            "status": "REACHABLE",
            "confidence": "HIGH",
            "entrypoint_ids": ["ep1", "ep2"],
            "attack_path_ids": ["ap1"],
            "unresolved_call_count": 2,
            "analysis_version": REACHABILITY_V2,
        }
        f = _finding(metadata={"reachability": reach})
        restored = Finding.from_dict(f.to_dict())
        assert restored.metadata["reachability"] == reach


# ─── ScoreCard round-trip ─────────────────────────────────────────────────────

class TestScoreCardRoundTrip:
    def test_all_scores_survive(self):
        sc = ScoreCard(
            security_score=72.5, quality_score=85.0,
            maintainability_score=80.0, architecture_score=90.0,
            compliance_score=65.0, overall_score=78.5,
        )
        restored = ScoreCard.from_dict(sc.to_dict())
        assert restored.security_score == 72.5
        assert restored.quality_score == 85.0
        assert restored.maintainability_score == 80.0
        assert restored.architecture_score == 90.0
        assert restored.compliance_score == 65.0
        assert restored.overall_score == 78.5

    def test_grade_survives(self):
        for grade in Grade:
            sc = ScoreCard(grade=grade)
            assert ScoreCard.from_dict(sc.to_dict()).grade == grade

    def test_missing_keys_use_defaults(self):
        sc = ScoreCard.from_dict({})
        assert sc.overall_score == 100.0

    def test_unknown_keys_ignored(self):
        sc = ScoreCard.from_dict({"future": "value", "overall": 80.0})
        assert sc.overall_score == 80.0


# ─── ScanResult round-trip ────────────────────────────────────────────────────

class TestScanResultRoundTrip:
    def test_scan_id_survives(self):
        assert ScanResult.from_dict(_scan().to_dict()).scan_id == "abc12345"

    def test_project_name_survives(self):
        assert ScanResult.from_dict(_scan().to_dict()).project_name == "test-project"

    def test_scan_mode_survives(self):
        assert ScanResult.from_dict(_scan().to_dict()).scan_mode == ScanMode.FULL

    def test_profile_survives(self):
        assert ScanResult.from_dict(_scan().to_dict()).profile == "security"

    def test_files_scanned_survives(self):
        assert ScanResult.from_dict(_scan().to_dict()).files_scanned == 100

    def test_lines_scanned_survives(self):
        assert ScanResult.from_dict(_scan().to_dict()).lines_scanned == 5000

    def test_duration_seconds_survives(self):
        assert ScanResult.from_dict(_scan().to_dict()).duration_seconds == 12.34

    def test_languages_detected_survive(self):
        assert ScanResult.from_dict(_scan().to_dict()).languages_detected == ["Python"]

    def test_frameworks_detected_survive(self):
        assert ScanResult.from_dict(_scan().to_dict()).frameworks_detected == ["FastAPI"]

    def test_scanners_run_survive(self):
        assert ScanResult.from_dict(_scan().to_dict()).scanners_run == ["sast", "secrets"]

    def test_scores_survive(self):
        r = ScanResult.from_dict(_scan().to_dict())
        assert r.scores.security_score == 72.5
        assert r.scores.overall_score == 78.5

    def test_findings_count_survives(self):
        r = ScanResult.from_dict(_scan(with_findings=True).to_dict())
        assert len(r.findings) == 1

    def test_empty_findings_survive(self):
        r = ScanResult.from_dict(_scan(with_findings=False).to_dict())
        assert r.findings == []

    def test_finding_metadata_survives_scan_round_trip(self):
        """Critical: reachability in finding.metadata must survive ScanResult round-trip."""
        r = ScanResult.from_dict(_scan(with_findings=True).to_dict())
        rf = r.findings[0]
        assert rf.metadata["reachability"]["status"] == "REACHABLE"
        assert rf.metadata["custom"] == 42

    def test_scan_metadata_block_survives(self):
        """attack_paths.v1 block must survive verbatim."""
        r = ScanResult.from_dict(_scan(with_metadata=True).to_dict())
        assert r.metadata["attack_paths"]["schema_version"] == ATTACK_PATHS_V1

    def test_scan_started_at_survives(self):
        r = ScanResult.from_dict(_scan().to_dict())
        assert r.scan_started_at == datetime(2026, 6, 25, 0, 0, 0, tzinfo=UTC)

    def test_scan_completed_at_survives(self):
        r = ScanResult.from_dict(_scan().to_dict())
        assert r.scan_completed_at == datetime(2026, 6, 25, 0, 0, 12, tzinfo=UTC)

    def test_null_timestamps_survive(self):
        r = ScanResult(scan_started_at=None, scan_completed_at=None)
        restored = ScanResult.from_dict(r.to_dict())
        assert restored.scan_started_at is None
        assert restored.scan_completed_at is None

    def test_schema_version_in_output(self):
        d = _scan().to_dict()
        assert d["schema_version"] == SCAN_RESULT_V1

    def test_unknown_keys_ignored(self):
        d = _scan().to_dict()
        d["future_field_v99"] = "value"
        r = ScanResult.from_dict(d)
        assert r.scan_id == "abc12345"

    def test_json_round_trip(self):
        s = _scan(with_findings=True, with_metadata=True)
        json_str = json.dumps(s.to_dict())
        restored = ScanResult.from_dict(json.loads(json_str))
        assert restored.scan_id == s.scan_id
        assert len(restored.findings) == 1
        assert restored.metadata["attack_paths"]["schema_version"] == ATTACK_PATHS_V1

    def test_all_scan_modes_survive(self):
        for mode in ScanMode:
            s = ScanResult(scan_mode=mode)
            assert ScanResult.from_dict(s.to_dict()).scan_mode == mode

    def test_check_round_trip_returns_no_diffs(self):
        s = _scan(with_findings=True, with_metadata=True)
        orig = s.to_dict()
        restored = ScanResult.from_dict(orig).to_dict()
        diffs = check_round_trip(orig, restored)
        assert diffs == [], f"Round-trip diffs: {diffs}"

    def test_large_findings_list(self):
        findings = [_finding(f"f-{i}") for i in range(200)]
        s = ScanResult(findings=findings)
        restored = ScanResult.from_dict(s.to_dict())
        assert len(restored.findings) == 200
        assert restored.findings[0].id == "f-0"
        assert restored.findings[199].id == "f-199"


# ─── ScanResult with complex attack_paths.v1 metadata ────────────────────────

class TestAttackPathsMetadataPreservation:
    def _scan_with_attack_paths(self) -> ScanResult:
        ap_block = {
            "schema_version": ATTACK_PATHS_V1,
            "entrypoints": [
                {"id": "ep1", "node_id": "api.handler", "kind": "api",
                 "confidence": "HIGH", "evidence": "FastAPI route"}
            ],
            "attack_paths": [
                {"id": "ap1", "finding_id": "f-001", "entrypoint_id": "ep1",
                 "path": ["api.handler", "db.query"],
                 "confidence": "HIGH", "explain": "Direct path"}
            ],
            "finding_meta": {
                "f-001": {"status": "REACHABLE", "confidence": "HIGH",
                          "entrypoint_ids": ["ep1"], "attack_path_ids": ["ap1"],
                          "unresolved_call_count": 0, "analysis_version": REACHABILITY_V2}
            },
            "stats": {"entrypoints": 1, "attack_paths": 1},
            "analysis_complete": True,
            "limits_hit": {"max_entrypoints_bfs_hit": True, "entrypoints_skipped": 5},
        }
        f = _finding(metadata={"reachability": {
            "status": "REACHABLE", "confidence": "HIGH",
            "entrypoint_ids": ["ep1"], "attack_path_ids": ["ap1"],
            "unresolved_call_count": 0, "analysis_version": REACHABILITY_V2,
        }})
        return ScanResult(findings=[f], metadata={"attack_paths": ap_block})

    def test_entrypoints_survive(self):
        s = self._scan_with_attack_paths()
        r = ScanResult.from_dict(s.to_dict())
        ep = r.metadata["attack_paths"]["entrypoints"][0]
        assert ep["id"] == "ep1"
        assert ep["kind"] == "api"

    def test_attack_paths_survive(self):
        s = self._scan_with_attack_paths()
        r = ScanResult.from_dict(s.to_dict())
        ap = r.metadata["attack_paths"]["attack_paths"][0]
        assert ap["id"] == "ap1"
        assert ap["path"] == ["api.handler", "db.query"]

    def test_finding_meta_survives(self):
        s = self._scan_with_attack_paths()
        r = ScanResult.from_dict(s.to_dict())
        fm = r.metadata["attack_paths"]["finding_meta"]["f-001"]
        assert fm["status"] == "REACHABLE"

    def test_limits_hit_survives(self):
        s = self._scan_with_attack_paths()
        r = ScanResult.from_dict(s.to_dict())
        lh = r.metadata["attack_paths"]["limits_hit"]
        assert lh["max_entrypoints_bfs_hit"] is True
        assert lh["entrypoints_skipped"] == 5

    def test_analysis_complete_survives(self):
        s = self._scan_with_attack_paths()
        r = ScanResult.from_dict(s.to_dict())
        assert r.metadata["attack_paths"]["analysis_complete"] is True

    def test_finding_reachability_and_attack_paths_both_survive(self):
        s = self._scan_with_attack_paths()
        r = ScanResult.from_dict(s.to_dict())
        rf = r.findings[0]
        assert rf.metadata["reachability"]["status"] == "REACHABLE"
        assert rf.metadata["reachability"]["attack_path_ids"] == ["ap1"]


# ─── versions.py registry ─────────────────────────────────────────────────────

class TestVersionsRegistry:
    def test_scan_result_v1_value(self):
        assert SCAN_RESULT_V1 == "scan_result.v1"

    def test_finding_v1_value(self):
        assert FINDING_V1 == "finding.v1"

    def test_attack_paths_v1_value(self):
        assert ATTACK_PATHS_V1 == "attack_paths.v1"

    def test_reachability_v2_value(self):
        assert REACHABILITY_V2 == "reachability.v2"

    def test_risk_attribution_v1_value(self):
        assert RISK_ATTRIBUTION_V1 == "risk_attribution_v2.v1"

    def test_supported_scan_result_versions_contains_v1(self):
        assert SCAN_RESULT_V1 in SUPPORTED_SCAN_RESULT_VERSIONS

    def test_supported_finding_versions_contains_v1(self):
        assert FINDING_V1 in SUPPORTED_FINDING_VERSIONS

    def test_scan_result_schema_version_matches_versions_module(self):
        from venruk.core.models import SCAN_RESULT_SCHEMA_VERSION
        assert SCAN_RESULT_SCHEMA_VERSION == SCAN_RESULT_V1


# ─── serialization.py helpers ────────────────────────────────────────────────

class TestSerializationHelpers:
    def test_current_schema_version_returns_string(self):
        v = current_schema_version()
        assert isinstance(v, str)
        assert len(v) > 0

    def test_current_schema_version_matches_constant(self):
        assert current_schema_version() == CURRENT_INTELLIGENCE_SCHEMA

    def test_is_supported_version_scan_result_v1(self):
        assert is_supported_version(SCAN_RESULT_V1, domain="scan_result") is True

    def test_is_supported_version_unknown_returns_false(self):
        assert is_supported_version("scan_result.v99", domain="scan_result") is False

    def test_is_supported_version_finding_v1(self):
        assert is_supported_version(FINDING_V1, domain="finding") is True

    def test_is_supported_version_attack_paths_v1(self):
        assert is_supported_version(ATTACK_PATHS_V1, domain="attack_paths") is True

    def test_is_supported_version_unknown_domain_returns_false(self):
        assert is_supported_version("x.v1", domain="unknown_domain") is False

    def test_validate_scan_schema_valid_dict(self):
        ok, errors = validate_scan_schema(_scan().to_dict())
        assert ok is True
        assert errors == []

    def test_validate_scan_schema_non_dict_fails(self):
        ok, errors = validate_scan_schema("not a dict")
        assert ok is False
        assert any("dict" in e for e in errors)

    def test_validate_scan_schema_missing_findings_fails(self):
        d = _scan().to_dict()
        del d["findings"]
        ok, errors = validate_scan_schema(d)
        assert ok is False
        assert any("findings" in e for e in errors)

    def test_validate_scan_schema_findings_not_list_fails(self):
        d = _scan().to_dict()
        d["findings"] = "not a list"
        ok, errors = validate_scan_schema(d)
        assert ok is False

    def test_validate_scan_schema_unknown_version_flagged(self):
        d = _scan().to_dict()
        d["schema_version"] = "scan_result.v99"
        ok, errors = validate_scan_schema(d)
        assert ok is False
        assert any("unsupported" in e for e in errors)

    def test_validate_finding_schema_valid(self):
        ok, errors = validate_finding_schema(_finding().to_dict())
        assert ok is True
        assert errors == []

    def test_validate_finding_schema_non_dict_fails(self):
        ok, errors = validate_finding_schema(42)
        assert ok is False

    def test_validate_finding_schema_missing_id_fails(self):
        d = _finding().to_dict()
        del d["id"]
        ok, errors = validate_finding_schema(d)
        assert ok is False
        assert any("'id'" in e for e in errors)

    def test_validate_finding_schema_missing_location_file_fails(self):
        d = _finding().to_dict()
        d["location"] = {"start_line": 1, "end_line": 2}
        ok, errors = validate_finding_schema(d)
        assert ok is False

    def test_validate_finding_schema_unknown_keys_not_errors(self):
        d = _finding().to_dict()
        d["future_v99"] = "x"
        ok, errors = validate_finding_schema(d)
        assert ok is True

    def test_check_round_trip_identical_dicts(self):
        s = _scan()
        d = s.to_dict()
        assert check_round_trip(d, d) == []

    def test_check_round_trip_detects_diff(self):
        s = _scan()
        orig = s.to_dict()
        modified = dict(orig)
        modified["scan_id"] = "different"
        diffs = check_round_trip(orig, modified)
        assert any("scan_id" in diff for diff in diffs)

    def test_check_round_trip_ignores_summary(self):
        s = _scan()
        orig = s.to_dict()
        modified = dict(orig)
        modified["summary"] = {"total": 999}  # derived field — not checked
        diffs = check_round_trip(orig, modified)
        assert not any("summary" in diff for diff in diffs)


# ─── Backward compatibility: old cache.py location format ────────────────────

class TestBackwardCompatibility:
    """Old serialized findings (from cache.py _finding_to_dict) must still load."""

    def _old_cache_finding(self) -> dict:
        return {
            "id": "old-f-001",
            "title": "Old Finding",
            "description": "From old cache format",
            "severity": "high",
            "category": "security",
            "confidence": "medium",
            "location": {
                "file_path": "src/old.py",
                "start_line": 5,
                "end_line": 8,
                "start_col": None,
                "end_col": None,
                "snippet": None,
            },
            "rule_id": "CC-SEC-001",
            "scanner": "sast",
            "cwe_id": None,
            "owasp_id": None,
            "cvss_score": None,
            "fix_suggestion": None,
            "fix_diff": None,
            "effort_minutes": None,
            "references": [],
            "tags": [],
            "metadata": {},
            "fingerprint": "abcdef1234567890",
        }

    def test_old_cache_format_loads(self):
        f = Finding.from_dict(self._old_cache_finding())
        assert f.id == "old-f-001"
        assert f.location.file_path == "src/old.py"

    def test_old_cache_format_without_schema_version_loads(self):
        d = self._old_cache_finding()
        assert "schema_version" not in d
        f = Finding.from_dict(d)
        assert f.id == "old-f-001"

    def test_old_scan_result_without_timestamps_loads(self):
        d = _scan().to_dict()
        del d["scan_started_at"]
        del d["scan_completed_at"]
        r = ScanResult.from_dict(d)
        assert r.scan_started_at is None
        assert r.scan_completed_at is None

    def test_old_scan_result_without_profile_loads(self):
        d = _scan().to_dict()
        del d["profile"]
        r = ScanResult.from_dict(d)
        assert r.profile is None

    def test_old_finding_without_metadata_loads(self):
        d = self._old_cache_finding()
        del d["metadata"]
        f = Finding.from_dict(d)
        assert f.metadata == {}

    def test_old_finding_without_tags_loads(self):
        d = self._old_cache_finding()
        del d["tags"]
        f = Finding.from_dict(d)
        assert f.tags == []
