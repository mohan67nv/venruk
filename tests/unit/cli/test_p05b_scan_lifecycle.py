"""
P0.5b — Scan lifecycle timestamp characterization tests.

TDD: written BEFORE the implementation.
Tests 1-15 are RED against the current code, then turn GREEN after the fix.

Groups
------
1. ScanResult model: field existence, dataclass integrity          — 4 tests
2. ScanService: temporal correctness, throwaway elimination        — 4 tests
3. SARIF: start/end distinctness, UTC-awareness, offline fallback  — 4 tests
4. Serialization: to_dict() schema contract                        — 3 tests

Total: 15 tests
"""

from __future__ import annotations

import ast
import dataclasses
import inspect
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from codecto.core.models import ScanResult


# ══════════════════════════════════════════════════════════════════════════════
# 1. ScanResult model — field existence and dataclass integrity
# ══════════════════════════════════════════════════════════════════════════════


class TestScanResultModelFields:
    """
    P0.5b adds two new fields. The existing timestamp field and all
    dataclass guarantees must remain intact.
    """

    def test_scan_result_has_scan_started_at_field(self) -> None:
        """scan_started_at must appear in dataclasses.fields()."""
        field_names = {f.name for f in dataclasses.fields(ScanResult)}
        assert "scan_started_at" in field_names, (
            "ScanResult.scan_started_at field is missing. "
            "Add it as 'scan_started_at: datetime | None = None'."
        )

    def test_scan_result_has_scan_completed_at_field(self) -> None:
        """scan_completed_at must appear in dataclasses.fields()."""
        field_names = {f.name for f in dataclasses.fields(ScanResult)}
        assert "scan_completed_at" in field_names, (
            "ScanResult.scan_completed_at field is missing. "
            "Add it as 'scan_completed_at: datetime | None = None'."
        )

    def test_scan_result_timestamp_still_constructable_by_keyword(self) -> None:
        """
        ScanResult(timestamp=...) must continue to work.
        The timestamp field must NOT be converted to a property.
        """
        ts = datetime.now(UTC)
        try:
            result = ScanResult(timestamp=ts)
        except TypeError as exc:
            pytest.fail(
                f"ScanResult(timestamp=...) raised TypeError: {exc}. "
                "timestamp must remain an explicit dataclass field."
            )
        assert result.timestamp == ts

    def test_scan_result_timestamp_appears_in_dataclasses_asdict(self) -> None:
        """
        dataclasses.asdict(result) must include the 'timestamp' key.
        This would fail if timestamp were converted to a property.
        """
        ts = datetime.now(UTC)
        result = ScanResult(timestamp=ts)
        d = dataclasses.asdict(result)
        assert "timestamp" in d, (
            "dataclasses.asdict(result) does not contain 'timestamp'. "
            "timestamp must remain an explicit dataclass field."
        )
        assert d["timestamp"] == ts


# ══════════════════════════════════════════════════════════════════════════════
# 2. ScanService — temporal correctness and throwaway elimination
# ══════════════════════════════════════════════════════════════════════════════


class TestScanServiceLifecycleTimestamps:
    """
    ScanService.scan() must:
    - Capture scan_started_at before pipeline execution.
    - Capture scan_completed_at after pipeline completion.
    - Set timestamp = scan_completed_at (not from a throwaway ScanResult()).
    - Preserve started < completed ordering.
    """

    def _minimal_context_mock(self) -> MagicMock:
        """Return a minimal PipelineContext-like mock."""
        ctx = MagicMock()
        ctx.manifest.languages = {}
        ctx.manifest.frameworks = []
        ctx.manifest.line_count = 0
        ctx.findings = []
        ctx.scanner_names = []
        ctx.scan_mode.value = "quick"
        ctx.attack_paths = []
        ctx.original_source_files = []
        ctx.timings = {}
        return ctx

    def test_scan_service_sets_scan_started_at(self, tmp_path: Path) -> None:
        """scan() must populate result.scan_started_at (not None)."""
        from codecto.app.scan_service import ScanService

        svc = ScanService(root_path=tmp_path)
        result = svc.scan()
        assert result.scan_started_at is not None, (
            "result.scan_started_at is None after scan(). "
            "ScanService must capture datetime.now(UTC) before pipeline execution."
        )

    def test_scan_service_sets_scan_completed_at(self, tmp_path: Path) -> None:
        """scan() must populate result.scan_completed_at (not None)."""
        from codecto.app.scan_service import ScanService

        svc = ScanService(root_path=tmp_path)
        result = svc.scan()
        assert result.scan_completed_at is not None, (
            "result.scan_completed_at is None after scan(). "
            "ScanService must capture datetime.now(UTC) after pipeline completion."
        )

    def test_scan_started_at_before_scan_completed_at(self, tmp_path: Path) -> None:
        """Temporal ordering invariant: started < completed."""
        from codecto.app.scan_service import ScanService

        svc = ScanService(root_path=tmp_path)
        result = svc.scan()
        assert result.scan_started_at is not None
        assert result.scan_completed_at is not None
        assert result.scan_started_at <= result.scan_completed_at, (
            f"scan_started_at ({result.scan_started_at}) is after "
            f"scan_completed_at ({result.scan_completed_at}). "
            "Temporal ordering violated."
        )

    def test_scan_service_timestamp_equals_scan_completed_at(
        self, tmp_path: Path
    ) -> None:
        """
        result.timestamp must equal result.scan_completed_at.
        This ensures backward compat: existing consumers of result.timestamp
        get the same value as the new scan_completed_at field.
        Also verifies the throwaway ScanResult().timestamp antipattern is gone.
        """
        from codecto.app.scan_service import ScanService

        svc = ScanService(root_path=tmp_path)
        result = svc.scan()
        assert result.scan_completed_at is not None
        assert result.timestamp == result.scan_completed_at, (
            f"result.timestamp ({result.timestamp}) != "
            f"result.scan_completed_at ({result.scan_completed_at}). "
            "ScanService must set timestamp=scan_completed_at explicitly."
        )


# ══════════════════════════════════════════════════════════════════════════════
# 3. SARIF — start/end distinctness, UTC-awareness, offline fallback
# ══════════════════════════════════════════════════════════════════════════════


class TestSarifLifecycleTimestamps:
    """
    SARIF startTimeUtc and endTimeUtc must be distinct when scan lifecycle
    timestamps are available, must be UTC-aware, and must degrade gracefully
    when scan_started_at is None (offline report generation path).
    """

    def _make_result_with_lifecycle(
        self,
        started_at: datetime | None = None,
        completed_at: datetime | None = None,
        delay_seconds: float = 1.0,
    ) -> ScanResult:
        """Build a ScanResult that simulates post-P0.5b ScanService output."""
        start = started_at or datetime.now(UTC)
        end = completed_at or (start + timedelta(seconds=delay_seconds))
        return ScanResult(
            scan_id="test-sarif",
            project_name="test",
            scan_started_at=start,
            scan_completed_at=end,
            timestamp=end,
            duration_seconds=delay_seconds,
        )

    def _make_result_offline(self) -> ScanResult:
        """
        Simulate an offline report-generation ScanResult (no scan lifecycle).
        scan_started_at and scan_completed_at are None; timestamp is set.
        """
        ts = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
        return ScanResult(
            scan_id="offline",
            project_name="offline",
            timestamp=ts,
        )

    def test_sarif_start_time_differs_from_end_time_when_lifecycle_available(
        self,
    ) -> None:
        """
        startTimeUtc must not equal endTimeUtc when scan_started_at and
        scan_completed_at are both set and distinct.
        """
        from codecto.reports.sarif import generate_sarif_report

        result = self._make_result_with_lifecycle(delay_seconds=2.0)
        data = json.loads(generate_sarif_report(result))
        invocation = data["runs"][0]["invocations"][0]

        start = invocation["startTimeUtc"]
        end = invocation["endTimeUtc"]
        assert start != end, (
            f"SARIF startTimeUtc == endTimeUtc == {start!r}. "
            "They must differ when scan_started_at and scan_completed_at are set."
        )

    def test_sarif_start_time_is_before_end_time(self) -> None:
        """Parsed startTimeUtc must precede endTimeUtc."""
        from codecto.reports.sarif import generate_sarif_report

        result = self._make_result_with_lifecycle(delay_seconds=3.0)
        data = json.loads(generate_sarif_report(result))
        invocation = data["runs"][0]["invocations"][0]

        start = datetime.fromisoformat(invocation["startTimeUtc"])
        end = datetime.fromisoformat(invocation["endTimeUtc"])
        assert start < end, (
            f"SARIF startTimeUtc ({start}) is not before endTimeUtc ({end})."
        )

    def test_sarif_invocation_timestamps_are_utc_aware(self) -> None:
        """Both startTimeUtc and endTimeUtc must parse as UTC-aware datetimes."""
        from codecto.reports.sarif import generate_sarif_report

        result = self._make_result_with_lifecycle(delay_seconds=1.0)
        data = json.loads(generate_sarif_report(result))
        invocation = data["runs"][0]["invocations"][0]

        for key in ("startTimeUtc", "endTimeUtc"):
            ts_str = invocation[key]
            parsed = datetime.fromisoformat(ts_str)
            assert parsed.tzinfo is not None, (
                f"SARIF {key} = {ts_str!r} parsed as naive datetime. "
                "It must be UTC-aware."
            )

    def test_sarif_falls_back_to_timestamp_when_started_at_is_none(self) -> None:
        """
        When scan_started_at is None (offline report generation),
        startTimeUtc must fall back to result.timestamp.
        The report must not raise and must produce valid UTC-aware strings.
        """
        from codecto.reports.sarif import generate_sarif_report

        result = self._make_result_offline()
        try:
            sarif_str = generate_sarif_report(result)
        except Exception as exc:
            pytest.fail(
                f"generate_sarif_report raised with scan_started_at=None: {exc}"
            )

        data = json.loads(sarif_str)
        invocation = data["runs"][0]["invocations"][0]

        for key in ("startTimeUtc", "endTimeUtc"):
            ts_str = invocation[key]
            parsed = datetime.fromisoformat(ts_str)
            assert parsed.tzinfo is not None, (
                f"Fallback SARIF {key} = {ts_str!r} is not UTC-aware."
            )


# ══════════════════════════════════════════════════════════════════════════════
# 4. Serialization — to_dict() schema contract
# ══════════════════════════════════════════════════════════════════════════════


class TestScanResultToDictSchema:
    """
    to_dict() must preserve existing keys and emit new lifecycle keys.
    No existing key may be removed or renamed.
    """

    def _make_full_result(self) -> ScanResult:
        start = datetime(2026, 6, 22, 10, 0, 0, tzinfo=UTC)
        end = datetime(2026, 6, 22, 10, 0, 5, tzinfo=UTC)
        return ScanResult(
            scan_id="serial-test",
            project_name="proj",
            scan_started_at=start,
            scan_completed_at=end,
            timestamp=end,
            duration_seconds=5.0,
        )

    def test_to_dict_preserves_timestamp_key(self) -> None:
        """Existing 'timestamp' key must still be present in to_dict()."""
        d = self._make_full_result().to_dict()
        assert "timestamp" in d, (
            "to_dict() lost the 'timestamp' key. Backward compat broken."
        )

    def test_to_dict_contains_scan_started_at(self) -> None:
        """'scan_started_at' key must be present in to_dict() after P0.5b."""
        d = self._make_full_result().to_dict()
        assert "scan_started_at" in d, (
            "to_dict() missing 'scan_started_at'. "
            "Add it to the serialization schema."
        )
        assert d["scan_started_at"] is not None, (
            "'scan_started_at' is None in to_dict() despite being set."
        )

    def test_to_dict_contains_scan_completed_at(self) -> None:
        """'scan_completed_at' key must be present in to_dict() after P0.5b."""
        d = self._make_full_result().to_dict()
        assert "scan_completed_at" in d, (
            "to_dict() missing 'scan_completed_at'. "
            "Add it to the serialization schema."
        )
        assert d["scan_completed_at"] is not None, (
            "'scan_completed_at' is None in to_dict() despite being set."
        )
