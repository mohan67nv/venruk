"""
S2 — Top-Level Schema Versioning — characterization tests.

TDD: written BEFORE implementation.

Context (V1 Stabilization Reconciliation Review, S2):
    Internal metadata sections already carry schema versions
    (reachability.v1, ownership.v1, risk_attribution_v2.v1, pipeline.v1).
    However, the top-level JSON report envelope and SARIF run.properties
    block have no schema version contract.  External consumers (CI
    integrations, dashboards, SAST platforms) cannot safely detect future
    format evolution.

Fix:
    1. ScanResult.to_dict() must include "schema_version": "scan_result.v1"
       as the FIRST key so it is immediately visible to consumers.
    2. SARIF run.properties must include "codecto:schemaVersion": "scan_result.v1".

Constant:
    SCAN_RESULT_SCHEMA_VERSION = "scan_result.v1"
    Defined in models.py so both to_dict() and any future serializer can
    import it without duplication.

Test groups
-----------
Group 1: JSON / to_dict() schema version          (4 tests)
Group 2: SARIF schema version                      (3 tests)
Group 3: Existing keys non-regression              (2 tests)
Group 4: Internal metadata schema versions intact  (3 tests)
Group 5: Round-trip JSON compatibility             (2 tests)

Total: 14 tests
"""

from __future__ import annotations

import json

import pytest

from codecto.core.models import ScanResult


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_result(metadata: dict | None = None) -> ScanResult:
    return ScanResult(
        project_name="s2-test",
        metadata=metadata or {},
    )


def _make_result_with_metadata() -> ScanResult:
    return _make_result({
        "reachability": {"schema_version": "reachability.v1", "findings_reachable": 1},
        "ownership": {"schema_version": "ownership.v1", "unique_owners": 2},
        "risk_attribution_v2": {
            "schema_version": "risk_attribution_v2.v1",
            "findings_scope": "scanner_findings_only",
            "owners": {},
        },
        "pipeline": {
            "schema_version": "pipeline.v1",
            "stages": {"scanning": {"duration_ms": 10.0, "status": "success"}},
            "total_duration_ms": 10.0,
        },
    })


# ──────────────────────────────────────────────────────────────────────────────
# Group 1: JSON / to_dict() schema version
# ──────────────────────────────────────────────────────────────────────────────

class TestJsonSchemaVersion:

    def test_to_dict_contains_schema_version_key(self) -> None:
        """
        to_dict() must include a top-level 'schema_version' key.

        RED: currently absent — 'schema_version' is not in models.py:419-444.
        """
        result = _make_result()
        d = result.to_dict()
        assert "schema_version" in d, (
            "S2: ScanResult.to_dict() does not include 'schema_version'. "
            "External consumers cannot detect format evolution. "
            "Add \"schema_version\": SCAN_RESULT_SCHEMA_VERSION to to_dict()."
        )

    def test_to_dict_schema_version_value_is_scan_result_v1(self) -> None:
        """
        The value must be the canonical string 'scan_result.v1'.

        RED: key is absent, so value is obviously wrong.
        """
        result = _make_result()
        d = result.to_dict()
        assert d.get("schema_version") == "scan_result.v1", (
            f"Expected 'scan_result.v1', got {d.get('schema_version')!r}."
        )

    def test_schema_version_is_first_key_in_to_dict(self) -> None:
        """
        schema_version must appear FIRST in the dict to be immediately
        visible to streaming parsers and consumers.

        RED: key does not exist at all.
        """
        result = _make_result()
        d = result.to_dict()
        first_key = next(iter(d))
        assert first_key == "schema_version", (
            f"'schema_version' must be the first key in to_dict(). "
            f"Got '{first_key}' first."
        )

    def test_json_report_output_contains_schema_version(self) -> None:
        """
        generate_json_report() must include schema_version in its output.
        json_report.py calls result.to_dict() so this flows through directly.

        RED: key does not exist in to_dict() yet.
        """
        from codecto.reports.json_report import generate_json_report

        result = _make_result()
        data = json.loads(generate_json_report(result))
        assert data.get("schema_version") == "scan_result.v1", (
            "json_report output does not contain schema_version == 'scan_result.v1'."
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 2: SARIF schema version
# ──────────────────────────────────────────────────────────────────────────────

class TestSarifSchemaVersion:

    def test_sarif_run_properties_contains_codecto_schema_version(self) -> None:
        """
        SARIF run.properties must include 'codecto:schemaVersion'.

        RED: currently absent from sarif.py:99-105.
        """
        from codecto.reports.sarif import generate_sarif_report

        result = _make_result()
        sarif = json.loads(generate_sarif_report(result))
        props = sarif["runs"][0]["properties"]
        assert "codecto:schemaVersion" in props, (
            "S2: SARIF run.properties does not contain 'codecto:schemaVersion'. "
            "Add 'codecto:schemaVersion': 'scan_result.v1' to the properties block."
        )

    def test_sarif_schema_version_value_is_scan_result_v1(self) -> None:
        """
        The SARIF property value must be 'scan_result.v1'.

        RED: key is absent.
        """
        from codecto.reports.sarif import generate_sarif_report

        result = _make_result()
        sarif = json.loads(generate_sarif_report(result))
        props = sarif["runs"][0]["properties"]
        assert props.get("codecto:schemaVersion") == "scan_result.v1", (
            f"Expected 'scan_result.v1', got {props.get('codecto:schemaVersion')!r}."
        )

    def test_sarif_existing_properties_remain_intact(self) -> None:
        """
        Adding codecto:schemaVersion must not remove any existing SARIF properties.

        RED: key is absent, but the existing keys are present — these must stay.
        """
        from codecto.reports.sarif import generate_sarif_report

        result = _make_result()
        sarif = json.loads(generate_sarif_report(result))
        props = sarif["runs"][0]["properties"]
        existing = {
            "codecto:scanMode",
            "codecto:projectName",
            "codecto:overallScore",
            "codecto:grade",
            "codecto:filesScanned",
        }
        missing = existing - set(props.keys())
        assert not missing, (
            f"S2 fix removed existing SARIF run.properties keys: {missing}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 3: Existing to_dict() keys non-regression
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
        "metadata",
    }

    def test_all_existing_to_dict_keys_still_present(self) -> None:
        """
        Adding schema_version must not remove any existing to_dict() key.
        """
        result = _make_result()
        d = result.to_dict()
        missing = self._EXISTING_KEYS - set(d.keys())
        assert not missing, (
            f"S2 fix removed existing to_dict() keys: {missing}"
        )

    def test_no_unexpected_keys_added(self) -> None:
        """
        After S2 fix, to_dict() must have exactly the existing 17 keys
        plus 'schema_version'. No other keys may be added.
        """
        result = _make_result()
        d = result.to_dict()
        expected = self._EXISTING_KEYS | {"schema_version"}
        unexpected = set(d.keys()) - expected
        assert not unexpected, (
            f"to_dict() contains unexpected keys after S2 fix: {unexpected}"
        )


# ──────────────────────────────────────────────────────────────────────────────
# Group 4: Internal metadata schema versions remain unchanged
# ──────────────────────────────────────────────────────────────────────────────

class TestInternalMetadataIntact:
    """
    Verify that adding the top-level schema_version does not disturb
    any of the P1.1/P1.4 internal metadata schema versions.
    """

    def test_reachability_schema_version_unchanged(self) -> None:
        result = _make_result_with_metadata()
        d = result.to_dict()
        assert d["metadata"]["reachability"]["schema_version"] == "reachability.v1"

    def test_pipeline_schema_version_unchanged(self) -> None:
        result = _make_result_with_metadata()
        d = result.to_dict()
        assert d["metadata"]["pipeline"]["schema_version"] == "pipeline.v1"

    def test_risk_attribution_v2_schema_version_unchanged(self) -> None:
        result = _make_result_with_metadata()
        d = result.to_dict()
        assert d["metadata"]["risk_attribution_v2"]["schema_version"] == "risk_attribution_v2.v1"


# ──────────────────────────────────────────────────────────────────────────────
# Group 5: Round-trip JSON compatibility
# ──────────────────────────────────────────────────────────────────────────────

class TestRoundTripCompatibility:

    def test_to_dict_is_json_serialisable(self) -> None:
        """
        to_dict() output (including schema_version) must be JSON-serialisable.
        """
        result = _make_result_with_metadata()
        d = result.to_dict()
        try:
            raw = json.dumps(d)
        except (TypeError, ValueError) as exc:
            pytest.fail(f"to_dict() is not JSON-serialisable after S2 fix: {exc}")
        reparsed = json.loads(raw)
        assert reparsed["schema_version"] == "scan_result.v1"

    def test_constant_importable_from_models(self) -> None:
        """
        SCAN_RESULT_SCHEMA_VERSION must be importable from codecto.core.models
        so downstream code can reference the canonical value without a magic string.

        RED: constant does not yet exist.
        """
        try:
            from codecto.core.models import SCAN_RESULT_SCHEMA_VERSION
        except ImportError:
            pytest.fail(
                "S2: SCAN_RESULT_SCHEMA_VERSION is not importable from "
                "codecto.core.models. Add the constant before using it in to_dict()."
            )
        assert SCAN_RESULT_SCHEMA_VERSION == "scan_result.v1", (
            f"Expected 'scan_result.v1', got {SCAN_RESULT_SCHEMA_VERSION!r}."
        )
