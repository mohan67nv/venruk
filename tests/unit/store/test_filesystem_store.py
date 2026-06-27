"""
GA-4B Intelligence Store — FilesystemStore + Discovery tests.
"""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

from venruk.store import (
    FilesystemStore,
    IntelligenceStore,
    ScanManifest,
    StoreIndex,
    StoreManifest,
    create_store,
    discover_store,
    get_or_create_store,
    is_store_initialized,
    open_store,
    ScanAlreadyExistsError,
    ScanNotFoundError,
    StoreNotInitializedError,
    SCAN_ARTIFACT_V1,
    STORE_V1,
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
        metadata={"reachability": {"status": "REACHABLE"}},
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


@pytest.fixture
def store_dir(tmp_path):
    return tmp_path / "repo"


@pytest.fixture
def store(store_dir):
    store_dir.mkdir()
    return FilesystemStore.init(store_dir)


# ─── Store lifecycle ──────────────────────────────────────────────────────────

class TestStoreLifecycle:
    def test_init_creates_store_root(self, store_dir):
        store_dir.mkdir()
        FilesystemStore.init(store_dir)
        assert (store_dir / ".venruk" / "store").is_dir()

    def test_init_creates_scans_dir(self, store_dir):
        store_dir.mkdir()
        FilesystemStore.init(store_dir)
        assert (store_dir / ".venruk" / "store" / "scans").is_dir()

    def test_init_creates_store_manifest(self, store_dir):
        store_dir.mkdir()
        FilesystemStore.init(store_dir)
        assert (store_dir / ".venruk" / "store" / "store_manifest.json").exists()

    def test_init_idempotent(self, store_dir):
        store_dir.mkdir()
        FilesystemStore.init(store_dir)
        FilesystemStore.init(store_dir)  # second call must not raise or overwrite

    def test_init_returns_filesystem_store(self, store_dir):
        store_dir.mkdir()
        s = FilesystemStore.init(store_dir)
        assert isinstance(s, FilesystemStore)
        assert isinstance(s, IntelligenceStore)

    def test_from_project_opens_existing(self, store_dir):
        store_dir.mkdir()
        FilesystemStore.init(store_dir)
        s = FilesystemStore.from_project(store_dir)
        assert isinstance(s, FilesystemStore)

    def test_from_project_raises_if_not_initialized(self, store_dir):
        store_dir.mkdir()
        with pytest.raises(StoreNotInitializedError):
            FilesystemStore.from_project(store_dir)

    def test_store_manifest_version_is_correct(self, store_dir):
        store_dir.mkdir()
        s = FilesystemStore.init(store_dir)
        m = s.read_manifest()
        assert m.store_version == STORE_V1

    def test_version_negotiation_not_needing_upgrade(self, store_dir):
        store_dir.mkdir()
        s = FilesystemStore.init(store_dir)
        assert s.needs_upgrade() is False

    def test_supported_versions_contains_store_v1(self, store_dir):
        store_dir.mkdir()
        s = FilesystemStore.init(store_dir)
        assert STORE_V1 in s.supported_versions()

    def test_current_version_is_store_v1(self, store_dir):
        store_dir.mkdir()
        s = FilesystemStore.init(store_dir)
        assert s.current_version() == STORE_V1

    def test_context_manager_protocol(self, store_dir):
        store_dir.mkdir()
        with FilesystemStore.init(store_dir) as s:
            assert isinstance(s, FilesystemStore)


# ─── save_scan ────────────────────────────────────────────────────────────────

class TestSaveScan:
    def test_save_scan_returns_manifest(self, store):
        r = _scan()
        m = store.save_scan(r)
        assert isinstance(m, ScanManifest)
        assert m.scan_id == r.scan_id

    def test_save_scan_creates_artifact_file(self, store):
        r = _scan()
        store.save_scan(r)
        artifact = store.scans_dir / f"{r.scan_id}.json"
        assert artifact.exists()

    def test_save_scan_artifact_has_scan_result_key(self, store):
        r = _scan()
        store.save_scan(r)
        data = json.loads((store.scans_dir / f"{r.scan_id}.json").read_text())
        assert "scan_result" in data
        assert "manifest" in data
        assert data["artifact_version"] == SCAN_ARTIFACT_V1

    def test_save_scan_updates_index(self, store):
        store.save_scan(_scan("s1"))
        store.save_scan(_scan("s2"))
        assert store.has_scan("s1")
        assert store.has_scan("s2")

    def test_save_scan_updates_latest(self, store):
        store.save_scan(_scan("s1"))
        store.save_scan(_scan("s2"))
        latest = store.latest_scan()
        assert latest is not None

    def test_save_scan_duplicate_raises(self, store):
        store.save_scan(_scan("dup"))
        with pytest.raises(ScanAlreadyExistsError):
            store.save_scan(_scan("dup"))

    def test_save_scan_overwrite_replaces(self, store):
        r1 = _scan("dup", n_findings=1)
        r2 = _scan("dup", n_findings=3)
        store.save_scan(r1)
        store.save_scan(r2, overwrite=True)
        restored = store.load_scan("dup")
        assert len(restored.findings) == 3

    def test_save_scan_with_git_info_in_manifest(self, store):
        r = _scan()
        m = store.save_scan(r, git_commit="deadbeef", git_branch="main")
        assert m.git_commit == "deadbeef"
        assert m.git_branch == "main"

    def test_save_scan_no_tmp_file_leftover(self, store):
        r = _scan()
        store.save_scan(r)
        tmp = store.scans_dir / f"{r.scan_id}.json.tmp"
        assert not tmp.exists()

    def test_save_scan_requires_initialized_store(self, tmp_path):
        uninitialized_root = tmp_path / "uninit" / ".venruk" / "store"
        uninitialized_root.mkdir(parents=True)
        s = FilesystemStore(uninitialized_root)
        with pytest.raises(StoreNotInitializedError):
            s.save_scan(_scan())


# ─── load_scan ────────────────────────────────────────────────────────────────

class TestLoadScan:
    def test_load_scan_returns_scan_result(self, store):
        r = _scan()
        store.save_scan(r)
        restored = store.load_scan(r.scan_id)
        assert restored.scan_id == r.scan_id

    def test_load_scan_preserves_findings_count(self, store):
        r = _scan(n_findings=5)
        store.save_scan(r)
        assert len(store.load_scan(r.scan_id).findings) == 5

    def test_load_scan_preserves_finding_metadata(self, store):
        r = _scan(n_findings=1)
        store.save_scan(r)
        rf = store.load_scan(r.scan_id).findings[0]
        assert rf.metadata["reachability"]["status"] == "REACHABLE"

    def test_load_scan_preserves_scores(self, store):
        r = _scan()
        store.save_scan(r)
        assert store.load_scan(r.scan_id).scores.security_score == 72.5

    def test_load_scan_preserves_metadata_block(self, store):
        r = _scan()
        store.save_scan(r)
        meta = store.load_scan(r.scan_id).metadata
        assert meta["attack_paths"]["schema_version"] == "attack_paths.v1"

    def test_load_scan_missing_raises(self, store):
        with pytest.raises(ScanNotFoundError):
            store.load_scan("no-such-scan")

    def test_load_scan_missing_message_has_scan_id(self, store):
        with pytest.raises(ScanNotFoundError) as exc_info:
            store.load_scan("missing-id")
        assert "missing-id" in str(exc_info.value)


# ─── has_scan / delete_scan ────────────────────────────────────────────────────

class TestHasAndDeleteScan:
    def test_has_scan_true_after_save(self, store):
        store.save_scan(_scan("s1"))
        assert store.has_scan("s1") is True

    def test_has_scan_false_before_save(self, store):
        assert store.has_scan("nonexistent") is False

    def test_delete_scan_returns_true(self, store):
        store.save_scan(_scan("s1"))
        assert store.delete_scan("s1") is True

    def test_delete_scan_removes_artifact(self, store):
        store.save_scan(_scan("s1"))
        store.delete_scan("s1")
        assert not store.has_scan("s1")

    def test_delete_scan_missing_returns_false(self, store):
        assert store.delete_scan("no-such") is False

    def test_delete_scan_updates_index(self, store):
        store.save_scan(_scan("s1"))
        store.save_scan(_scan("s2"))
        store.delete_scan("s1")
        ids = [m.scan_id for m in store.list_scans()]
        assert "s1" not in ids
        assert "s2" in ids

    def test_delete_all_scans_empties_list(self, store):
        store.save_scan(_scan("s1"))
        store.save_scan(_scan("s2"))
        store.delete_scan("s1")
        store.delete_scan("s2")
        assert store.list_scans() == []


# ─── latest_scan / list_scans ─────────────────────────────────────────────────

class TestLatestAndList:
    def test_latest_scan_none_when_empty(self, store):
        assert store.latest_scan() is None

    def test_latest_scan_returns_most_recent(self, store):
        store.save_scan(_scan("s1"))
        store.save_scan(_scan("s2"))
        latest = store.latest_scan()
        assert latest is not None
        assert latest.scan_id in ("s1", "s2")

    def test_list_scans_empty(self, store):
        assert store.list_scans() == []

    def test_list_scans_returns_manifests(self, store):
        store.save_scan(_scan("s1"))
        store.save_scan(_scan("s2"))
        scans = store.list_scans()
        assert len(scans) == 2
        ids = {m.scan_id for m in scans}
        assert ids == {"s1", "s2"}

    def test_list_scans_ordered_newest_first(self, store):
        # save_scan uses scan_completed_at for ordering
        r1 = _scan("s1")
        r1.scan_completed_at = datetime(2026, 1, 1, tzinfo=UTC)
        r2 = _scan("s2")
        r2.scan_completed_at = datetime(2026, 6, 1, tzinfo=UTC)
        store.save_scan(r1)
        store.save_scan(r2)
        scans = store.list_scans()
        assert scans[0].scan_id == "s2"

    def test_list_scans_does_not_load_full_scan_results(self, store):
        """list_scans() must return ScanManifest objects, not ScanResult."""
        for i in range(3):
            store.save_scan(_scan(f"s{i}"))
        scans = store.list_scans()
        assert all(isinstance(m, ScanManifest) for m in scans)

    def test_multiple_saves_correct_count(self, store):
        for i in range(10):
            store.save_scan(_scan(f"scan-{i:03d}"))
        assert len(store.list_scans()) == 10


# ─── write/read manifest + index ─────────────────────────────────────────────

class TestManifestAndIndex:
    def test_read_manifest_returns_store_manifest(self, store):
        m = store.read_manifest()
        assert isinstance(m, StoreManifest)

    def test_read_manifest_none_if_not_initialized(self, tmp_path):
        store_root = tmp_path / "empty_store"
        store_root.mkdir()
        s = FilesystemStore(store_root)
        assert s.read_manifest() is None

    def test_write_manifest_round_trips(self, store):
        m = store.read_manifest()
        m.engine_version = "0.2.0"
        store.write_manifest(m)
        m2 = store.read_manifest()
        assert m2.engine_version == "0.2.0"

    def test_read_index_returns_store_index(self, store):
        idx = store.read_index()
        assert isinstance(idx, StoreIndex)

    def test_write_index_round_trips(self, store):
        idx = StoreIndex()
        idx.add(ScanManifest(scan_id="manual"))
        store.write_index(idx)
        restored = store.read_index()
        assert restored.get("manual") is not None


# ─── Discovery ────────────────────────────────────────────────────────────────

class TestDiscovery:
    def test_is_store_initialized_false_before_init(self, tmp_path):
        (tmp_path / "project").mkdir()
        assert is_store_initialized(tmp_path / "project") is False

    def test_is_store_initialized_true_after_init(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        FilesystemStore.init(p)
        assert is_store_initialized(p) is True

    def test_create_store_returns_intelligence_store(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        s = create_store(p)
        assert isinstance(s, IntelligenceStore)

    def test_create_store_initializes_store(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        create_store(p)
        assert is_store_initialized(p)

    def test_create_store_idempotent(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        create_store(p)
        create_store(p)  # must not raise
        assert is_store_initialized(p)

    def test_open_store_raises_if_not_initialized(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        with pytest.raises(StoreNotInitializedError):
            open_store(p)

    def test_open_store_returns_store_if_initialized(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        create_store(p)
        s = open_store(p)
        assert isinstance(s, IntelligenceStore)

    def test_get_or_create_creates_if_absent(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        s = get_or_create_store(p)
        assert isinstance(s, IntelligenceStore)
        assert is_store_initialized(p)

    def test_get_or_create_opens_if_present(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        create_store(p)
        s = get_or_create_store(p)
        assert isinstance(s, IntelligenceStore)

    def test_discover_store_finds_store(self, tmp_path):
        p = tmp_path / "project"
        p.mkdir()
        create_store(p)
        s = discover_store(p)
        assert s is not None
        assert isinstance(s, IntelligenceStore)

    def test_discover_store_returns_none_if_not_found(self, tmp_path):
        s = discover_store(tmp_path / "no_store_here")
        assert s is None

    def test_discover_store_walks_up(self, tmp_path):
        project = tmp_path / "project"
        project.mkdir()
        create_store(project)
        nested = project / "src" / "subpkg"
        nested.mkdir(parents=True)
        s = discover_store(nested)
        assert s is not None


# ─── Round-trip correctness ───────────────────────────────────────────────────

class TestRoundTrip:
    def test_full_scan_round_trip_through_store(self, store):
        r = _scan(n_findings=3)
        store.save_scan(r)
        restored = store.load_scan(r.scan_id)

        assert restored.scan_id == r.scan_id
        assert restored.project_name == r.project_name
        assert restored.scan_mode == r.scan_mode
        assert restored.files_scanned == r.files_scanned
        assert len(restored.findings) == 3
        assert restored.scores.security_score == r.scores.security_score
        assert restored.metadata["attack_paths"]["schema_version"] == "attack_paths.v1"

    def test_finding_metadata_preserved_through_store(self, store):
        r = _scan(n_findings=1)
        store.save_scan(r)
        rf = store.load_scan(r.scan_id).findings[0]
        assert rf.metadata["reachability"]["status"] == "REACHABLE"

    def test_large_scan_round_trip(self, store):
        r = _scan(n_findings=100)
        store.save_scan(r)
        restored = store.load_scan(r.scan_id)
        assert len(restored.findings) == 100

    def test_empty_findings_round_trip(self, store):
        r = _scan(n_findings=0)
        store.save_scan(r)
        restored = store.load_scan(r.scan_id)
        assert restored.findings == []


# ─── Backward / forward compatibility ────────────────────────────────────────

class TestCompatibility:
    def test_store_tolerates_unknown_artifact_keys(self, store, tmp_path):
        """A future artifact with extra keys must still load."""
        r = _scan()
        store.save_scan(r)
        artifact_path = store.scans_dir / f"{r.scan_id}.json"
        data = json.loads(artifact_path.read_text())
        data["future_key_v99"] = "some_value"
        artifact_path.write_text(json.dumps(data))
        # Should load without error
        restored = store.load_scan(r.scan_id)
        assert restored.scan_id == r.scan_id

    def test_store_manifest_with_extra_keys_loads(self, store):
        m = store.read_manifest()
        d = m.to_dict()
        d["new_enterprise_field"] = True
        store.write_manifest(StoreManifest.from_dict(d))
        restored = store.read_manifest()
        assert restored.store_version == STORE_V1

    def test_scan_manifest_without_analysis_complete_defaults_true(self):
        d = ScanManifest().to_dict()
        del d["analysis_complete"]
        m = ScanManifest.from_dict(d)
        assert m.analysis_complete is True

    def test_scan_manifest_without_git_info_defaults_none(self):
        d = ScanManifest().to_dict()
        del d["git_commit"]
        del d["git_branch"]
        m = ScanManifest.from_dict(d)
        assert m.git_commit is None
        assert m.git_branch is None
