"""
GA-4B Intelligence Store — GREEN tests (Part 1: models, writer, reader, versions).
"""
from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import pytest

from venruk.store import (
    CURRENT_STORE_VERSION,
    SCAN_ARTIFACT_V1,
    SCAN_MANIFEST_V1,
    STORE_INDEX_V1,
    STORE_MANIFEST_V1,
    STORE_V1,
    SUPPORTED_STORE_VERSIONS,
    ScanManifest,
    StoreIndex,
    StoreManifest,
    StoreWriter,
    StoreReader,
    StoreError,
    StoreCorruptedError,
    ScanNotFoundError,
    ScanAlreadyExistsError,
    StoreNotInitializedError,
    UnsupportedStoreVersionError,
    ManifestError,
    StoreWriteError,
)
from venruk.core.models import (
    ConfidenceLevel, Finding, FindingCategory, Grade, Location,
    ScanMode, ScanResult, ScoreCard, Severity,
)


# ─── helpers ──────────────────────────────────────────────────────────────────

def _loc() -> Location:
    return Location(file_path="src/app.py", start_line=10, end_line=13)


def _finding(fid="f-001") -> Finding:
    return Finding(
        id=fid, title="SQL Injection", description="desc",
        severity=Severity.CRITICAL, category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH, location=_loc(),
        rule_id="CC-SEC-001", scanner="sast",
        metadata={"reachability": {"status": "REACHABLE", "confidence": "HIGH"}},
        tags=["sql"],
    )


def _scan(scan_id="scan-001", *, n_findings=1) -> ScanResult:
    return ScanResult(
        scan_id=scan_id,
        project_name="test-repo",
        scan_mode=ScanMode.FULL,
        files_scanned=100,
        lines_scanned=5000,
        duration_seconds=12.5,
        scanners_run=["sast"],
        scores=ScoreCard(security_score=72.5, overall_score=78.5),
        findings=[_finding(f"f-{i:03d}") for i in range(n_findings)],
        metadata={"attack_paths": {"schema_version": "attack_paths.v1",
                                   "analysis_complete": True, "entrypoints": []}},
        scan_completed_at=datetime(2026, 6, 25, 0, 0, 0, tzinfo=UTC),
    )


# ─── Version constants ────────────────────────────────────────────────────────

class TestVersionConstants:
    def test_store_v1_value(self):
        assert STORE_V1 == "store.v1"

    def test_scan_artifact_v1_value(self):
        assert SCAN_ARTIFACT_V1 == "scan_artifact.v1"

    def test_scan_manifest_v1_value(self):
        assert SCAN_MANIFEST_V1 == "scan_manifest.v1"

    def test_store_manifest_v1_value(self):
        assert STORE_MANIFEST_V1 == "store_manifest.v1"

    def test_store_index_v1_value(self):
        assert STORE_INDEX_V1 == "store_index.v1"

    def test_current_store_version_is_v1(self):
        assert CURRENT_STORE_VERSION == STORE_V1

    def test_supported_versions_contains_v1(self):
        assert STORE_V1 in SUPPORTED_STORE_VERSIONS


# ─── Exceptions hierarchy ─────────────────────────────────────────────────────

class TestExceptions:
    def test_all_exceptions_inherit_store_error(self):
        for exc_cls in (StoreCorruptedError, ScanNotFoundError,
                        ScanAlreadyExistsError, StoreNotInitializedError,
                        UnsupportedStoreVersionError, StoreWriteError, ManifestError):
            assert issubclass(exc_cls, StoreError)

    def test_scan_not_found_has_scan_id(self):
        exc = ScanNotFoundError("abc123")
        assert exc.scan_id == "abc123"
        assert "abc123" in str(exc)

    def test_scan_already_exists_has_scan_id(self):
        exc = ScanAlreadyExistsError("abc123")
        assert exc.scan_id == "abc123"

    def test_unsupported_version_has_found_and_supported(self):
        exc = UnsupportedStoreVersionError("x.v99", frozenset({"x.v1"}))
        assert exc.found == "x.v99"
        assert "x.v1" in exc.supported


# ─── ScanManifest ─────────────────────────────────────────────────────────────

class TestScanManifest:
    def test_default_schema_version(self):
        assert ScanManifest().schema_version == SCAN_MANIFEST_V1

    def test_to_dict_includes_schema_version(self):
        assert ScanManifest().to_dict()["schema_version"] == SCAN_MANIFEST_V1

    def test_round_trip_all_fields(self):
        m = ScanManifest(
            scan_id="abc12345",
            timestamp=datetime(2026, 6, 25, 0, 0, 0, tzinfo=UTC),
            scan_mode="full",
            project_name="myrepo",
            git_commit="deadbeef",
            git_branch="main",
            engine_version="0.1.0",
            grade="B",
            files_scanned=500,
            lines_scanned=25000,
            findings_count=42,
            critical_count=3,
            high_count=10,
            duration_seconds=45.678,
            analysis_complete=True,
        )
        restored = ScanManifest.from_dict(m.to_dict())
        assert restored.scan_id == "abc12345"
        assert restored.project_name == "myrepo"
        assert restored.git_commit == "deadbeef"
        assert restored.git_branch == "main"
        assert restored.grade == "B"
        assert restored.files_scanned == 500
        assert restored.lines_scanned == 25000
        assert restored.findings_count == 42
        assert restored.critical_count == 3
        assert restored.high_count == 10
        assert abs(restored.duration_seconds - 45.678) < 0.001
        assert restored.analysis_complete is True

    def test_timestamp_survives_round_trip(self):
        ts = datetime(2026, 6, 25, 12, 30, 0, tzinfo=UTC)
        m = ScanManifest(timestamp=ts)
        assert ScanManifest.from_dict(m.to_dict()).timestamp == ts

    def test_null_git_fields_survive(self):
        m = ScanManifest(git_commit=None, git_branch=None)
        r = ScanManifest.from_dict(m.to_dict())
        assert r.git_commit is None
        assert r.git_branch is None

    def test_missing_optional_fields_use_defaults(self):
        d = {"schema_version": SCAN_MANIFEST_V1, "scan_id": "x"}
        m = ScanManifest.from_dict(d)
        assert m.git_commit is None
        assert m.git_branch is None
        assert m.findings_count == 0

    def test_unknown_fields_ignored(self):
        d = ScanManifest().to_dict()
        d["future_key"] = "value"
        m = ScanManifest.from_dict(d)
        assert m.schema_version == SCAN_MANIFEST_V1

    def test_from_scan_result_factory(self):
        r = _scan(scan_id="abc12345", n_findings=3)
        m = ScanManifest.from_scan_result(r, git_commit="abcdef1", git_branch="main")
        assert m.scan_id == "abc12345"
        assert m.findings_count == 3
        assert m.critical_count == 3
        assert m.grade == "A+"
        assert m.git_commit == "abcdef1"
        assert m.git_branch == "main"
        assert m.scan_mode == "full"

    def test_from_scan_result_analysis_complete_from_metadata(self):
        r = _scan()
        r.metadata["attack_paths"]["analysis_complete"] = False
        m = ScanManifest.from_scan_result(r)
        assert m.analysis_complete is False

    def test_is_json_serializable(self):
        m = ScanManifest(scan_id="x", git_commit="abc")
        json.dumps(m.to_dict())


# ─── StoreManifest ────────────────────────────────────────────────────────────

class TestStoreManifest:
    def test_default_schema_version(self):
        assert StoreManifest().schema_version == STORE_MANIFEST_V1

    def test_default_store_version(self):
        assert StoreManifest().store_version == STORE_V1

    def test_round_trip(self):
        m = StoreManifest(
            store_version=STORE_V1,
            created_at=datetime(2026, 1, 1, tzinfo=UTC),
            engine_version="0.1.0",
            root_path="/home/user/project",
            last_upgraded_at=None,
        )
        r = StoreManifest.from_dict(m.to_dict())
        assert r.store_version == STORE_V1
        assert r.engine_version == "0.1.0"
        assert r.root_path == "/home/user/project"
        assert r.last_upgraded_at is None

    def test_last_upgraded_at_survives(self):
        ts = datetime(2026, 6, 25, tzinfo=UTC)
        m = StoreManifest(last_upgraded_at=ts)
        assert StoreManifest.from_dict(m.to_dict()).last_upgraded_at == ts

    def test_null_last_upgraded_at_survives(self):
        m = StoreManifest(last_upgraded_at=None)
        assert StoreManifest.from_dict(m.to_dict()).last_upgraded_at is None

    def test_unknown_keys_ignored(self):
        d = StoreManifest().to_dict()
        d["future"] = "x"
        StoreManifest.from_dict(d)

    def test_is_json_serializable(self):
        json.dumps(StoreManifest().to_dict())


# ─── StoreIndex ───────────────────────────────────────────────────────────────

class TestStoreIndex:
    def _manifests(self, n: int) -> list[ScanManifest]:
        return [
            ScanManifest(
                scan_id=f"scan-{i:03d}",
                timestamp=datetime(2026, 6, i + 1, tzinfo=UTC),
            )
            for i in range(n)
        ]

    def test_empty_index(self):
        idx = StoreIndex()
        assert idx.entries == []
        assert idx.latest is None

    def test_add_orders_newest_first(self):
        idx = StoreIndex()
        for m in self._manifests(3):
            idx.add(m)
        assert idx.entries[0].scan_id == "scan-002"
        assert idx.entries[-1].scan_id == "scan-000"

    def test_latest_returns_newest(self):
        idx = StoreIndex()
        for m in self._manifests(3):
            idx.add(m)
        assert idx.latest.scan_id == "scan-002"

    def test_remove_existing_returns_true(self):
        idx = StoreIndex()
        for m in self._manifests(3):
            idx.add(m)
        assert idx.remove("scan-001") is True
        assert idx.get("scan-001") is None

    def test_remove_missing_returns_false(self):
        idx = StoreIndex()
        assert idx.remove("no-such-scan") is False

    def test_get_returns_correct_entry(self):
        idx = StoreIndex()
        for m in self._manifests(3):
            idx.add(m)
        assert idx.get("scan-001").scan_id == "scan-001"

    def test_get_missing_returns_none(self):
        idx = StoreIndex()
        assert idx.get("no-such-id") is None

    def test_round_trip(self):
        idx = StoreIndex()
        for m in self._manifests(5):
            idx.add(m)
        restored = StoreIndex.from_dict(idx.to_dict())
        assert len(restored.entries) == 5
        assert restored.latest.scan_id == idx.latest.scan_id

    def test_unknown_keys_ignored(self):
        idx = StoreIndex()
        d = idx.to_dict()
        d["future"] = "x"
        StoreIndex.from_dict(d)

    def test_is_json_serializable(self):
        idx = StoreIndex()
        for m in self._manifests(2):
            idx.add(m)
        json.dumps(idx.to_dict())


# ─── StoreWriter ──────────────────────────────────────────────────────────────

class TestStoreWriter:
    def test_write_json_creates_file(self, tmp_path):
        p = tmp_path / "test.json"
        StoreWriter.write_json(p, {"key": "value"})
        assert p.exists()
        data = json.loads(p.read_text())
        assert data["key"] == "value"

    def test_write_json_no_tmp_leftover(self, tmp_path):
        p = tmp_path / "test.json"
        StoreWriter.write_json(p, {"k": "v"})
        tmp = tmp_path / "test.json.tmp"
        assert not tmp.exists()

    def test_write_json_overwrites_existing(self, tmp_path):
        p = tmp_path / "test.json"
        StoreWriter.write_json(p, {"v": 1})
        StoreWriter.write_json(p, {"v": 2})
        assert json.loads(p.read_text())["v"] == 2

    def test_write_text_creates_file(self, tmp_path):
        p = tmp_path / "latest"
        StoreWriter.write_text(p, "scan-abc")
        assert p.read_text() == "scan-abc"

    def test_write_text_no_tmp_leftover(self, tmp_path):
        p = tmp_path / "latest"
        StoreWriter.write_text(p, "x")
        assert not (tmp_path / "latest.tmp").exists()

    def test_ensure_dir_creates_nested(self, tmp_path):
        nested = tmp_path / "a" / "b" / "c"
        StoreWriter.ensure_dir(nested)
        assert nested.is_dir()

    def test_ensure_dir_idempotent(self, tmp_path):
        d = tmp_path / "dir"
        StoreWriter.ensure_dir(d)
        StoreWriter.ensure_dir(d)
        assert d.is_dir()

    def test_write_json_raises_store_write_error_on_bad_path(self, tmp_path):
        p = tmp_path / "nonexistent_dir" / "file.json"
        with pytest.raises(StoreWriteError):
            StoreWriter.write_json(p, {"k": "v"})


# ─── StoreReader ──────────────────────────────────────────────────────────────

class TestStoreReader:
    def _write(self, path: Path, data: dict) -> None:
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_load_json_valid(self, tmp_path):
        p = tmp_path / "data.json"
        self._write(p, {"key": "value"})
        data = StoreReader._load_json(p)
        assert data["key"] == "value"

    def test_load_json_missing_raises_corrupted(self, tmp_path):
        with pytest.raises(StoreCorruptedError):
            StoreReader._load_json(tmp_path / "missing.json")

    def test_load_json_invalid_json_raises_corrupted(self, tmp_path):
        p = tmp_path / "bad.json"
        p.write_text("not json {{{")
        with pytest.raises(StoreCorruptedError):
            StoreReader._load_json(p)

    def test_load_json_array_raises_corrupted(self, tmp_path):
        p = tmp_path / "arr.json"
        self._write(p, [1, 2, 3])
        p.write_text("[1,2,3]")
        with pytest.raises(StoreCorruptedError):
            StoreReader._load_json(p)

    def test_read_store_manifest_valid(self, tmp_path):
        m = StoreManifest(root_path="/repo")
        p = tmp_path / "store_manifest.json"
        StoreWriter.write_json(p, m.to_dict())
        restored = StoreReader.read_store_manifest(p)
        assert restored.root_path == "/repo"

    def test_read_store_manifest_missing_raises_manifest_error(self, tmp_path):
        with pytest.raises(ManifestError):
            StoreReader.read_store_manifest(tmp_path / "missing.json")

    def test_read_store_manifest_unknown_version_raises(self, tmp_path):
        p = tmp_path / "store_manifest.json"
        self._write(p, {"schema_version": "store_manifest.v99", "store_version": "store.v1"})
        with pytest.raises(UnsupportedStoreVersionError):
            StoreReader.read_store_manifest(p)

    def test_read_store_index_missing_returns_empty(self, tmp_path):
        idx = StoreReader.read_store_index(tmp_path / "index.json")
        assert idx.entries == []

    def test_read_store_index_valid(self, tmp_path):
        idx = StoreIndex()
        idx.add(ScanManifest(scan_id="s1"))
        p = tmp_path / "index.json"
        StoreWriter.write_json(p, idx.to_dict())
        restored = StoreReader.read_store_index(p)
        assert restored.entries[0].scan_id == "s1"

    def test_read_latest_scan_id_missing_returns_none(self, tmp_path):
        result = StoreReader.read_latest_scan_id(tmp_path / "latest")
        assert result is None

    def test_read_latest_scan_id_present(self, tmp_path):
        p = tmp_path / "latest"
        p.write_text("scan-abc\n")
        assert StoreReader.read_latest_scan_id(p) == "scan-abc"

    def test_read_scan_artifact_missing_raises_corrupted(self, tmp_path):
        with pytest.raises(StoreCorruptedError):
            StoreReader.read_scan_artifact(tmp_path / "missing.json")

    def test_read_scan_artifact_valid(self, tmp_path):
        s = _scan()
        from venruk.store._models import ScanManifest as SM
        m = SM.from_scan_result(s)
        artifact = {
            "artifact_version": SCAN_ARTIFACT_V1,
            "manifest": m.to_dict(),
            "scan_result": s.to_dict(),
        }
        p = tmp_path / "scan-001.json"
        StoreWriter.write_json(p, artifact)
        restored = StoreReader.read_scan_artifact(p)
        assert restored.scan_id == s.scan_id

    def test_read_scan_artifact_missing_scan_result_raises(self, tmp_path):
        p = tmp_path / "bad.json"
        self._write(p, {"artifact_version": SCAN_ARTIFACT_V1})
        with pytest.raises(StoreCorruptedError, match="missing 'scan_result'"):
            StoreReader.read_scan_artifact(p)
