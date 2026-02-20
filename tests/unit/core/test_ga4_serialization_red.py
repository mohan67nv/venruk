"""
GA-4 Foundation — Serialization RED Tests.

Characterization tests proving that serialization gaps exist BEFORE the
GA-4 foundation work is implemented.  These tests MUST FAIL on the
current codebase.  They become the regression guard once the fixes land.

Gaps proven here:
  RED-1  Finding.to_dict() drops metadata, tags, fix_diff, effort_minutes, timestamp
  RED-2  Finding has no from_dict() — cannot reconstruct from serialized form
  RED-3  ScanResult has no from_dict() — cannot reconstruct from serialized form
  RED-4  ScanResult round-trip loses findings.metadata (reachability evicted)
  RED-5  No centralized schema version registry — strings are scattered
  RED-6  No validate_scan_schema() helper exists
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest

from venruk.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanMode,
    ScanResult,
    ScoreCard,
    Severity,
)


# ─── helpers ──────────────────────────────────────────────────────────────────


def _make_location(file_path: str = "src/app.py", start_line: int = 10) -> Location:
    return Location(
        file_path=file_path,
        start_line=start_line,
        end_line=start_line + 3,
        start_col=4,
        end_col=40,
        snippet="x = eval(user_input)",
    )


def _make_finding(
    fid: str = "f-001",
    *,
    with_metadata: bool = False,
    with_tags: bool = False,
    with_fix_diff: bool = False,
    with_effort: bool = False,
    with_timestamp: bool = False,
    with_ai: bool = False,
) -> Finding:
    return Finding(
        id=fid,
        title="SQL Injection",
        description="Unsanitised input in query",
        severity=Severity.CRITICAL,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=_make_location(),
        rule_id="CC-SEC-001",
        scanner="sast",
        cwe_id="CWE-89",
        owasp_id="A03:2021",
        fix_suggestion="Use parameterised queries",
        fix_diff="--- a/src/app.py\n+++ b/src/app.py\n@@ -10 +10 @@\n-eval(x)\n+safe(x)" if with_fix_diff else None,
        effort_minutes=30 if with_effort else None,
        references=["https://owasp.org/A03"],
        tags=["injection", "sql"] if with_tags else [],
        metadata={"reachability": {"status": "REACHABLE", "confidence": "HIGH"}, "custom": 42} if with_metadata else {},
        ai_status=None,
        ai_confidence=0.95 if with_ai else None,
        ai_reasoning="Model confirmed" if with_ai else None,
        timestamp=datetime(2026, 6, 25, 0, 0, 0, tzinfo=UTC) if with_timestamp else datetime.now(UTC),
    )


def _make_scan_result(*, with_findings: bool = True, with_metadata: bool = True) -> ScanResult:
    findings = [_make_finding("f-001", with_metadata=True, with_tags=True, with_fix_diff=True, with_effort=True)] if with_findings else []
    result = ScanResult(
        scan_id="abc12345",
        project_name="test-project",
        scan_mode=ScanMode.FULL,
        profile="security",
        files_scanned=100,
        lines_scanned=5000,
        languages_detected=["Python", "JavaScript"],
        frameworks_detected=["FastAPI", "React"],
        scanners_run=["sast", "secrets", "deps"],
        findings=findings,
        scores=ScoreCard(
            security_score=72.5,
            quality_score=85.0,
            maintainability_score=80.0,
            architecture_score=90.0,
            compliance_score=65.0,
            overall_score=78.5,
        ),
        duration_seconds=12.34,
        metadata={"attack_paths": {"schema_version": "attack_paths.v1", "entrypoints": []}} if with_metadata else {},
    )
    return result


# ─── RED-1: Finding.to_dict() silently drops fields ───────────────────────────


class TestRed1FindingToDictMissingFields:
    """Finding.to_dict() currently omits metadata, tags, fix_diff, effort_minutes, timestamp."""

    def test_finding_to_dict_drops_metadata(self):
        f = _make_finding(with_metadata=True)
        d = f.to_dict()
        assert "metadata" in d, (
            "RED-1a FAIL: Finding.to_dict() must include 'metadata' key. "
            f"Got keys: {list(d.keys())}"
        )

    def test_finding_to_dict_drops_tags(self):
        f = _make_finding(with_tags=True)
        d = f.to_dict()
        assert "tags" in d, (
            "RED-1b FAIL: Finding.to_dict() must include 'tags' key. "
            f"Got keys: {list(d.keys())}"
        )

    def test_finding_to_dict_drops_fix_diff(self):
        f = _make_finding(with_fix_diff=True)
        d = f.to_dict()
        assert "fix_diff" in d, (
            "RED-1c FAIL: Finding.to_dict() must include 'fix_diff' key. "
            f"Got keys: {list(d.keys())}"
        )

    def test_finding_to_dict_drops_effort_minutes(self):
        f = _make_finding(with_effort=True)
        d = f.to_dict()
        assert "effort_minutes" in d, (
            "RED-1d FAIL: Finding.to_dict() must include 'effort_minutes' key. "
            f"Got keys: {list(d.keys())}"
        )

    def test_finding_to_dict_drops_timestamp(self):
        f = _make_finding(with_timestamp=True)
        d = f.to_dict()
        assert "timestamp" in d, (
            "RED-1e FAIL: Finding.to_dict() must include 'timestamp' key. "
            f"Got keys: {list(d.keys())}"
        )

    def test_finding_to_dict_drops_start_col_and_end_col(self):
        f = _make_finding()
        d = f.to_dict()
        loc = d["location"]
        assert "start_col" in loc, (
            "RED-1f FAIL: Finding.to_dict() location must include 'start_col'. "
            f"Got location keys: {list(loc.keys())}"
        )

    def test_finding_metadata_value_survives_serialization(self):
        f = _make_finding(with_metadata=True)
        d = f.to_dict()
        assert d.get("metadata", {}).get("reachability", {}).get("status") == "REACHABLE", (
            "RED-1g FAIL: metadata content not preserved in to_dict()"
        )


# ─── RED-2: Finding.from_dict() does not exist ────────────────────────────────


class TestRed2FindingFromDictMissing:
    """Finding has no from_dict() classmethod."""

    def test_finding_has_from_dict(self):
        assert hasattr(Finding, "from_dict"), (
            "RED-2a FAIL: Finding must have a 'from_dict' classmethod for round-trip."
        )

    def test_finding_round_trip_identity(self):
        if not hasattr(Finding, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding("f-rt", with_metadata=True, with_tags=True, with_fix_diff=True, with_effort=True)
        restored = Finding.from_dict(f.to_dict())
        assert restored.id == f.id
        assert restored.title == f.title
        assert restored.severity == f.severity
        assert restored.category == f.category
        assert restored.confidence == f.confidence
        assert restored.rule_id == f.rule_id
        assert restored.scanner == f.scanner
        assert restored.fingerprint == f.fingerprint

    def test_finding_round_trip_metadata_preserved(self):
        if not hasattr(Finding, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding(with_metadata=True)
        restored = Finding.from_dict(f.to_dict())
        assert restored.metadata.get("reachability", {}).get("status") == "REACHABLE"
        assert restored.metadata.get("custom") == 42

    def test_finding_round_trip_tags_preserved(self):
        if not hasattr(Finding, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding(with_tags=True)
        restored = Finding.from_dict(f.to_dict())
        assert restored.tags == ["injection", "sql"]

    def test_finding_round_trip_fix_diff_preserved(self):
        if not hasattr(Finding, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding(with_fix_diff=True)
        restored = Finding.from_dict(f.to_dict())
        assert restored.fix_diff is not None
        assert "eval(x)" in restored.fix_diff

    def test_finding_round_trip_location_complete(self):
        if not hasattr(Finding, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding()
        restored = Finding.from_dict(f.to_dict())
        assert restored.location.file_path == f.location.file_path
        assert restored.location.start_line == f.location.start_line
        assert restored.location.end_line == f.location.end_line
        assert restored.location.start_col == f.location.start_col
        assert restored.location.end_col == f.location.end_col
        assert restored.location.snippet == f.location.snippet

    def test_finding_from_dict_unknown_fields_ignored(self):
        if not hasattr(Finding, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding()
        d = f.to_dict()
        d["future_field_v99"] = "some_value"  # future schema extension
        restored = Finding.from_dict(d)  # must not raise
        assert restored.id == f.id

    def test_finding_from_dict_missing_optional_fields_use_defaults(self):
        if not hasattr(Finding, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding()
        d = f.to_dict()
        # Strip all optional fields
        for key in ("cwe_id", "owasp_id", "cvss_score", "fix_suggestion",
                    "fix_diff", "effort_minutes", "tags", "metadata",
                    "ai_status", "ai_confidence", "ai_reasoning", "owner",
                    "references", "is_root_cause", "related_findings",
                    "timestamp", "fingerprint"):
            d.pop(key, None)
        restored = Finding.from_dict(d)  # must not raise
        assert restored.metadata == {}
        assert restored.tags == []
        assert restored.fix_diff is None


# ─── RED-3: ScanResult.from_dict() does not exist ─────────────────────────────


class TestRed3ScanResultFromDictMissing:
    """ScanResult has no from_dict() classmethod — cannot reconstruct from disk."""

    def test_scan_result_has_from_dict(self):
        assert hasattr(ScanResult, "from_dict"), (
            "RED-3a FAIL: ScanResult must have a 'from_dict' classmethod."
        )

    def test_scan_result_round_trip_identity(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result()
        restored = ScanResult.from_dict(r.to_dict())
        assert restored.scan_id == r.scan_id
        assert restored.project_name == r.project_name
        assert restored.scan_mode == r.scan_mode
        assert restored.profile == r.profile
        assert restored.files_scanned == r.files_scanned
        assert restored.lines_scanned == r.lines_scanned
        assert restored.duration_seconds == r.duration_seconds

    def test_scan_result_round_trip_findings_count(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result(with_findings=True)
        restored = ScanResult.from_dict(r.to_dict())
        assert len(restored.findings) == len(r.findings)

    def test_scan_result_round_trip_scores(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result()
        restored = ScanResult.from_dict(r.to_dict())
        assert restored.scores.security_score == r.scores.security_score
        assert restored.scores.overall_score == r.scores.overall_score
        assert restored.scores.grade == r.scores.grade

    def test_scan_result_round_trip_metadata_preserved(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result(with_metadata=True)
        restored = ScanResult.from_dict(r.to_dict())
        assert "attack_paths" in restored.metadata
        assert restored.metadata["attack_paths"]["schema_version"] == "attack_paths.v1"

    def test_scan_result_round_trip_scanners_run(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result()
        restored = ScanResult.from_dict(r.to_dict())
        assert restored.scanners_run == r.scanners_run

    def test_scan_result_round_trip_languages_frameworks(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result()
        restored = ScanResult.from_dict(r.to_dict())
        assert restored.languages_detected == r.languages_detected
        assert restored.frameworks_detected == r.frameworks_detected

    def test_scan_result_round_trip_timestamps(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        now = datetime(2026, 6, 25, 12, 0, 0, tzinfo=UTC)
        r = ScanResult(
            scan_started_at=datetime(2026, 6, 25, 11, 59, 0, tzinfo=UTC),
            scan_completed_at=now,
        )
        restored = ScanResult.from_dict(r.to_dict())
        assert restored.scan_started_at == r.scan_started_at
        assert restored.scan_completed_at == r.scan_completed_at

    def test_scan_result_from_dict_unknown_fields_ignored(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result()
        d = r.to_dict()
        d["future_field_v99"] = "value"
        restored = ScanResult.from_dict(d)  # must not raise
        assert restored.scan_id == r.scan_id

    def test_scan_result_from_dict_empty_findings(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result(with_findings=False)
        restored = ScanResult.from_dict(r.to_dict())
        assert restored.findings == []

    def test_scan_result_json_round_trip(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        r = _make_scan_result(with_findings=True)
        json_str = json.dumps(r.to_dict())
        restored = ScanResult.from_dict(json.loads(json_str))
        assert restored.scan_id == r.scan_id
        assert len(restored.findings) == len(r.findings)


# ─── RED-4: Finding metadata (reachability) lost on ScanResult round-trip ─────


class TestRed4FindingMetadataLostOnRoundTrip:
    """Reachability metadata written to finding.metadata is lost after round-trip
    because Finding.to_dict() drops the metadata field."""

    def test_reachability_metadata_survives_scan_result_round_trip(self):
        if not hasattr(ScanResult, "from_dict"):
            pytest.skip("from_dict not yet implemented")
        f = _make_finding(with_metadata=True)
        r = ScanResult(findings=[f])
        restored = ScanResult.from_dict(r.to_dict())
        rf = restored.findings[0]
        assert rf.metadata.get("reachability", {}).get("status") == "REACHABLE", (
            "RED-4 FAIL: reachability metadata in finding.metadata must survive "
            "ScanResult serialization round-trip"
        )


# ─── RED-5: No centralized version registry ───────────────────────────────────


class TestRed5NoVersionRegistry:
    """No single source of truth for schema version strings."""

    def test_versions_module_exists(self):
        try:
            from venruk.core import versions  # noqa: F401
        except ImportError:
            pytest.fail(
                "RED-5a FAIL: venruk.core.versions module does not exist. "
                "Schema version strings are scattered across the codebase."
            )

    def test_versions_module_has_scan_result_version(self):
        try:
            from venruk.core.versions import SCAN_RESULT_V1
        except ImportError:
            pytest.fail(
                "RED-5b FAIL: venruk.core.versions.SCAN_RESULT_V1 not defined."
            )

    def test_versions_module_has_attack_paths_version(self):
        try:
            from venruk.core.versions import ATTACK_PATHS_V1
        except ImportError:
            pytest.fail(
                "RED-5c FAIL: venruk.core.versions.ATTACK_PATHS_V1 not defined."
            )

    def test_versions_module_has_reachability_version(self):
        try:
            from venruk.core.versions import REACHABILITY_V2
        except ImportError:
            pytest.fail(
                "RED-5d FAIL: venruk.core.versions.REACHABILITY_V2 not defined."
            )


# ─── RED-6: No serialization validation helpers ───────────────────────────────


class TestRed6NoSerializationHelpers:
    """No validate_scan_schema() / validate_finding_schema() helpers."""

    def test_serialization_module_exists(self):
        try:
            from venruk.core import serialization  # noqa: F401
        except ImportError:
            pytest.fail(
                "RED-6a FAIL: venruk.core.serialization module does not exist."
            )

    def test_validate_scan_schema_exists(self):
        try:
            from venruk.core.serialization import validate_scan_schema
            assert callable(validate_scan_schema)
        except ImportError:
            pytest.fail(
                "RED-6b FAIL: venruk.core.serialization.validate_scan_schema() not defined."
            )

    def test_validate_finding_schema_exists(self):
        try:
            from venruk.core.serialization import validate_finding_schema
            assert callable(validate_finding_schema)
        except ImportError:
            pytest.fail(
                "RED-6c FAIL: venruk.core.serialization.validate_finding_schema() not defined."
            )

    def test_current_schema_version_exists(self):
        try:
            from venruk.core.serialization import current_schema_version
            assert callable(current_schema_version)
        except ImportError:
            pytest.fail(
                "RED-6d FAIL: venruk.core.serialization.current_schema_version() not defined."
            )

    def test_is_supported_version_exists(self):
        try:
            from venruk.core.serialization import is_supported_version
            assert callable(is_supported_version)
        except ImportError:
            pytest.fail(
                "RED-6e FAIL: venruk.core.serialization.is_supported_version() not defined."
            )
