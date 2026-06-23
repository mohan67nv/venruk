"""
B1 — ScanResult Metadata Serialization characterization tests.

TDD: written BEFORE the implementation.

Confirmed V1 BLOCKER (V1 Release Verification + Consensus Review):

    ScanResult.to_dict() does NOT include the ``metadata`` field.
    All P1.1/P1.4/P1.4a intelligence is computed correctly and lives in
    ScanResult.metadata, but is silently dropped at the serialization
    boundary used by json_report.py → every JSON consumer.

After B1 fix:

1.  ``to_dict()`` must include a ``"metadata"`` key.
2.  All P1.1 sections must survive round-trip: reachability, ownership,
    risk_attribution, risk_attribution_v2.
3.  The P1.4/P1.4a pipeline section must survive round-trip.
4.  All pre-existing ``to_dict()`` keys must remain unchanged.
5.  The output must be JSON-serialisable.
6.  json_report.generate_json_report() output must contain ``"metadata"``.

Test groups
-----------
Group 1: metadata key presence           — 3 tests
Group 2: per-section survival            — 5 tests
Group 3: json_report integration         — 2 tests
Group 4: existing keys non-regression    — 2 tests

Total: 12 tests
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    ScanMode,
    ScanResult,
    Severity,
)


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_result(metadata: dict | None = None) -> ScanResult:
    return ScanResult(
        project_name="test-project",
        metadata=metadata or {},
    )


def _make_result_with_full_metadata() -> ScanResult:
    """Build a ScanResult carrying the five P1.1/P1.4 metadata sections."""
    return _make_result({
        "reachability": {
            "schema_version": "reachability.v1",
            "entrypoints_detected": 2,
            "findings_analyzed": 5,
            "findings_reachable": 1,
            "findings_unreachable": 2,
            "findings_unknown": 2,
            "attack_paths_total": 3,
            "attack_paths_max_length": 4,
            "attack_paths_min_length": 2,
            "entrypoints_used": 2,
            "unresolved_calls": 1,
        },
        "ownership": {
            "schema_version": "ownership.v1",
            "unique_owners": 3,
            "findings_with_owner": 4,
            "findings_without_owner": 1,
        },
        "risk_attribution": {
            "alice": {
                "critical": 0,
                "high": 2,
                "medium": 1,
                "low": 0,
                "total_findings": 3,
                "risk_score": 19.0,
                "blast_radius_services": 2,
            },
        },
        "risk_attribution_v2": {
            "schema_version": "risk_attribution_v2.v1",
            "findings_scope": "scanner_findings_only",
            "owners": {
                "alice": {
                    "reachable_findings": 1,
                    "unreachable_findings": 1,
                    "unknown_findings": 1,
                    "not_analyzed_findings": 0,
                    "attack_path_count": 2,
                    "total_findings": 3,
                    "risk_score": 19.0,
                },
            },
        },
        "pipeline": {
            "schema_version": "pipeline.v1",
            "stages": {
                "discovery": {"duration_ms": 12.1, "status": "success"},
                "scanning": {"duration_ms": 88.3, "status": "success"},
                "correlation": {"duration_ms": 3.2, "status": "success"},
                "graph": {"duration_ms": 45.0, "status": "success"},
                "enrichment": {"duration_ms": 0.1, "status": "skipped"},
                "risk": {"duration_ms": 0.1, "status": "skipped"},
            },
            "total_duration_ms": 148.8,
        },
    })


# ──────────────────────────────────────────────────────────────────────────────
# Group 1: metadata key presence
# ──────────────────────────────────────────────────────────────────────────────

class TestMetadataKeyPresence:

    def test_to_dict_contains_metadata_key(self) -> None:
        """
        to_dict() must include a 'metadata' key.

        RED: currently absent from models.py:419-443.
        """
        result = _make_result({"reachability": {"schema_version": "reachability.v1"}})
        d = result.to_dict()
        assert "metadata" in d, (
            "B1: ScanResult.to_dict() does not include 'metadata'. "
            "All P1.1 / P1.4 intelligence is silently dropped at the "
            "serialization boundary. Add 'metadata': self.metadata to to_dict()."
        )

    def test_to_dict_metadata_is_dict(self) -> None:
        """metadata value in to_dict() must be a dict."""
        result = _make_result({"key": "value"})
        d = result.to_dict()
        assert isinstance(d.get("metadata"), dict), (
            "to_dict()['metadata'] must be a dict."
        )

    def test_to_dict_metadata_empty_when_no_metadata(self) -> None:
        """When ScanResult has no metadata, to_dict()['metadata'] must be {}."""
        result = _make_result({})
        d = result.to_dict()
        assert d.get("metadata") == {}, (
            "to_dict()['metadata'] must be {} when ScanResult.metadata is {}."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 2: per-section survival
# ──────────────────────────────────────────────────────────────────────────────

class TestMetadataSectionSurvival:
    """Each P1.1/P1.4 section must survive the to_dict() round-trip intact."""

    def test_reachability_section_survives(self) -> None:
        result = _make_result_with_full_metadata()
        d = result.to_dict()
        assert "reachability" in d.get("metadata", {}), (
            "metadata['reachability'] absent from to_dict() output."
        )
        reach = d["metadata"]["reachability"]
        assert reach["schema_version"] == "reachability.v1"
        assert reach["entrypoints_detected"] == 2
        assert reach["findings_reachable"] == 1

    def test_ownership_section_survives(self) -> None:
        result = _make_result_with_full_metadata()
        d = result.to_dict()
        assert "ownership" in d.get("metadata", {}), (
            "metadata['ownership'] absent from to_dict() output."
        )
        own = d["metadata"]["ownership"]
        assert own["schema_version"] == "ownership.v1"
        assert own["unique_owners"] == 3

    def test_risk_attribution_section_survives(self) -> None:
        result = _make_result_with_full_metadata()
        d = result.to_dict()
        assert "risk_attribution" in d.get("metadata", {}), (
            "metadata['risk_attribution'] absent from to_dict() output."
        )
        ra = d["metadata"]["risk_attribution"]
        assert "alice" in ra
        assert ra["alice"]["risk_score"] == 19.0

    def test_risk_attribution_v2_section_survives(self) -> None:
        result = _make_result_with_full_metadata()
        d = result.to_dict()
        assert "risk_attribution_v2" in d.get("metadata", {}), (
            "metadata['risk_attribution_v2'] absent from to_dict() output."
        )
        rav2 = d["metadata"]["risk_attribution_v2"]
        assert rav2["schema_version"] == "risk_attribution_v2.v1"
        assert rav2["findings_scope"] == "scanner_findings_only"
        assert "alice" in rav2["owners"]

    def test_pipeline_section_survives(self) -> None:
        result = _make_result_with_full_metadata()
        d = result.to_dict()
        assert "pipeline" in d.get("metadata", {}), (
            "metadata['pipeline'] absent from to_dict() output."
        )
        pipe = d["metadata"]["pipeline"]
        assert pipe["schema_version"] == "pipeline.v1"
        assert "stages" in pipe
        assert pipe["stages"]["enrichment"]["status"] == "skipped"
        assert pipe["total_duration_ms"] == 148.8


# ──────────────────────────────────────────────────────────────────────────────
# Group 3: json_report integration
# ──────────────────────────────────────────────────────────────────────────────

class TestJsonReportIntegration:

    def test_json_report_output_contains_metadata(self, tmp_path: Path) -> None:
        """
        generate_json_report() must include metadata in its output.
        json_report.py calls result.to_dict() so this is a direct consequence of B1.
        """
        from codecto.reports.json_report import generate_json_report

        result = _make_result_with_full_metadata()
        json_str = generate_json_report(result)
        data = json.loads(json_str)
        assert "metadata" in data, (
            "json_report output does not contain 'metadata'. "
            "B1 fix must propagate through the report generation path."
        )
        assert "reachability" in data["metadata"]
        assert "pipeline" in data["metadata"]

    def test_full_metadata_is_json_serialisable(self) -> None:
        """
        to_dict() output containing all five metadata sections must be
        JSON-serialisable without error.
        """
        result = _make_result_with_full_metadata()
        d = result.to_dict()
        try:
            json_str = json.dumps(d)
        except (TypeError, ValueError) as exc:
            pytest.fail(f"to_dict() output is not JSON-serialisable: {exc}")

        reparsed = json.loads(json_str)
        assert reparsed["metadata"]["pipeline"]["schema_version"] == "pipeline.v1"


# ──────────────────────────────────────────────────────────────────────────────
# Group 4: existing keys non-regression
# ──────────────────────────────────────────────────────────────────────────────

class TestExistingKeysNonRegression:

    _EXISTING_KEYS = {
        "scan_id",
        "project_name",
        "timestamp",
        "scan_started_at",
        "scan_completed_at",
        "duration_seconds",
        "scan_mode",
        "profile",
        "files_scanned",
        "lines_scanned",
        "languages",
        "frameworks",
        "scanners_run",
        "scores",
        "summary",
        "findings",
    }

    def test_all_existing_keys_still_present(self) -> None:
        """
        Adding 'metadata' must not remove any existing to_dict() key.
        """
        result = _make_result()
        d = result.to_dict()
        missing = self._EXISTING_KEYS - set(d.keys())
        assert not missing, (
            f"B1 fix removed existing to_dict() keys: {missing}"
        )

    def test_no_extra_unexpected_keys(self) -> None:
        """
        After B1 fix, to_dict() must have exactly the existing keys plus
        'metadata' and 'schema_version'. No other keys may be added.
        """
        result = _make_result()
        d = result.to_dict()
        expected = self._EXISTING_KEYS | {"metadata", "schema_version"}
        unexpected = set(d.keys()) - expected
        assert not unexpected, (
            f"to_dict() contains unexpected keys after B1 fix: {unexpected}"
        )
