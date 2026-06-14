"""FND2 — storage tiers, residency enforcement, encryption."""
from __future__ import annotations

import json

import pytest

from venruk.contracts.snapshot import IntelligenceSnapshot
from venruk.store.encryption import SnapshotEncryptor
from venruk.store.exceptions import DataResidencyViolationError
from venruk.store.residency import (
    OrgDataPolicy,
    StoreResidencyPolicy,
    enforce_snapshot_residency,
    normalize_residency,
    org_policy_for_tenant,
)
from venruk.store.tiers import StorageTier, TIER_CONFIG, TieredFilesystemSnapshotProvider
from venruk.workspace import create_workspace
from venruk.workspace.diff import derive_changed_paths


def test_storage_tier_config_defined() -> None:
    assert StorageTier.HOT in TIER_CONFIG
    assert TIER_CONFIG[StorageTier.HOT]["backend"] == "redis"
    assert TIER_CONFIG[StorageTier.WARM]["retention_days"] == 90


def test_snapshot_incremental_fields_roundtrip(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snapshot = IntelligenceSnapshot.from_workspace(
        ws,
        parent_snapshot_id="snap-parent",
        changed_paths=("src/a.py", "src/b.py"),
        data_residency="eu",
    )
    restored = IntelligenceSnapshot.from_dict(snapshot.to_dict())
    assert restored.parent_snapshot_id == "snap-parent"
    assert restored.changed_paths == ("src/a.py", "src/b.py")
    assert restored.data_residency == "eu"


def test_derive_changed_paths_from_finding_delta(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "a.py").write_text("a\n")
    before_ws = create_workspace(root, persist=False, notify_runtime=False)
    before = IntelligenceSnapshot.from_workspace(before_ws)
    (root / "b.py").write_text("b\n")
    after_ws = create_workspace(root, persist=False, notify_runtime=False)
    paths = derive_changed_paths(before, after_ws)
    assert paths is not None


def test_eu_snapshot_hard_fails_on_us_store(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("print('hi')\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snapshot = IntelligenceSnapshot.from_workspace(ws, data_residency="eu")
    provider = TieredFilesystemSnapshotProvider(
        root,
        store_policy=StoreResidencyPolicy(
            store_id="us-east-1",
            allowed_residencies=frozenset({"us"}),
        ),
    )
    org_policy = org_policy_for_tenant("tenant-eu", "eu")
    with pytest.raises(DataResidencyViolationError, match="store"):
        provider.write_snapshot(snapshot, StorageTier.HOT, org_policy=org_policy)


def test_residency_allowed_write_and_read(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "main.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snapshot = IntelligenceSnapshot.from_workspace(ws, data_residency="eu")
    provider = TieredFilesystemSnapshotProvider(
        root,
        store_policy=StoreResidencyPolicy(
            store_id="eu-west-1",
            allowed_residencies=frozenset({"eu"}),
        ),
    )
    org_policy = org_policy_for_tenant("tenant-eu", "eu")
    provider.write_snapshot(snapshot, StorageTier.HOT, org_policy=org_policy)
    loaded = provider.read_snapshot(snapshot.snapshot_id)
    assert loaded is not None
    assert loaded.data_residency == "eu"
    summaries = provider.list_snapshots(snapshot.repo_id, limit=5)
    assert len(summaries) == 1
    assert summaries[0].tier == StorageTier.HOT


def test_org_policy_rejects_mismatched_residency() -> None:
    snapshot = IntelligenceSnapshot.from_dict(
        {
            "snapshot_id": "s1",
            "scan_id": "scan",
            "repo_id": "repo",
            "workspace_id": "ws",
            "content_hash": "hash",
            "workspace": {},
            "data_residency": "eu",
        }
    )
    policy = OrgDataPolicy(org_id="org", allowed_residencies=frozenset({"us"}))
    with pytest.raises(DataResidencyViolationError, match="org policy"):
        enforce_snapshot_residency(snapshot, policy)


def test_snapshot_encryptor_aes_gcm_roundtrip() -> None:
    encryptor = SnapshotEncryptor()
    dek = encryptor.generate_dek()
    plaintext = json.dumps({"snapshot_id": "snap-1", "secret": "finding-data"}).encode()
    ciphertext, nonce = encryptor.encrypt(plaintext, dek)
    assert ciphertext != plaintext
    assert len(nonce) == 12
    restored = encryptor.decrypt(ciphertext, nonce, dek)
    assert restored == plaintext


def test_normalize_residency_aliases() -> None:
    assert normalize_residency("eu-west-1") == "eu"
    assert normalize_residency("us-east-1") == "us"
    assert normalize_residency("ap-southeast-1") == "apac"


def test_archive_to_cold_writes_gzip(tmp_path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "app.py").write_text("y = 2\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    snapshot = IntelligenceSnapshot.from_workspace(ws)
    provider = TieredFilesystemSnapshotProvider(root)
    org_policy = org_policy_for_tenant("default", snapshot.data_residency)
    provider.write_snapshot(snapshot, StorageTier.WARM, org_policy=org_policy)
    provider.archive_to_cold(snapshot.snapshot_id)
    cold_path = root / ".venruk" / "store" / "snapshot_tiers" / "cold" / f"{snapshot.snapshot_id}.json.gz"
    assert cold_path.exists()
    summaries = provider.list_snapshots(snapshot.repo_id)
    assert summaries[0].tier == StorageTier.COLD
