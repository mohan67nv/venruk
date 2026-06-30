"""FND2 — storage tier definitions and provider protocol."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Protocol

from venruk.contracts.snapshot import IntelligenceSnapshot, SnapshotStore
from venruk.store.residency import OrgDataPolicy, StoreResidencyPolicy, enforce_snapshot_residency


class StorageTier(str, Enum):
    HOT = "hot"
    WARM = "warm"
    COLD = "cold"
    ANALYTICS = "analytics"


TIER_CONFIG: dict[StorageTier, dict[str, Any]] = {
    StorageTier.HOT: {"backend": "redis", "retention_days": 7},
    StorageTier.WARM: {"backend": "s3", "retention_days": 90},
    StorageTier.COLD: {"backend": "s3_gz", "retention_days": None},
    StorageTier.ANALYTICS: {"backend": "parquet", "retention_days": None},
}


@dataclass(frozen=True)
class SnapshotSummary:
    snapshot_id: str
    repo_id: str
    tier: StorageTier
    produced_at: datetime
    data_residency: str


class StorageProvider(Protocol):
    """Tier-aware snapshot persistence (sync — matches existing store layer)."""

    def write_snapshot(
        self,
        snapshot: IntelligenceSnapshot,
        tier: StorageTier,
        *,
        org_policy: OrgDataPolicy,
    ) -> Path: ...

    def read_snapshot(self, snapshot_id: str) -> IntelligenceSnapshot | None: ...

    def list_snapshots(self, repo_id: str, *, limit: int = 20) -> tuple[SnapshotSummary, ...]: ...

    def archive_to_cold(self, snapshot_id: str) -> None: ...


class TieredFilesystemSnapshotProvider:
    """
    Filesystem snapshot provider with tier metadata and residency enforcement.

    Hot/warm tiers share the canonical SnapshotStore; cold archives gzip copies.
    """

    def __init__(
        self,
        project_root: Path | str,
        *,
        store_policy: StoreResidencyPolicy | None = None,
        inner: SnapshotStore | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        self._inner = inner or SnapshotStore(self._root)
        self._store_policy = store_policy
        self._tier_root = self._root / ".venruk" / "store" / "snapshot_tiers"
        self._cold_root = self._tier_root / StorageTier.COLD.value

    def write_snapshot(
        self,
        snapshot: IntelligenceSnapshot,
        tier: StorageTier,
        *,
        org_policy: OrgDataPolicy,
    ) -> Path:
        enforce_snapshot_residency(snapshot, org_policy, store_policy=self._store_policy)
        path = self._inner.save(snapshot)
        self._write_tier_meta(snapshot, tier)
        return path

    def read_snapshot(self, snapshot_id: str) -> IntelligenceSnapshot | None:
        try:
            return self._inner.load(snapshot_id)
        except FileNotFoundError:
            return None

    def list_snapshots(self, repo_id: str, *, limit: int = 20) -> tuple[SnapshotSummary, ...]:
        out: list[SnapshotSummary] = []
        for snap in self._inner.list_recent(limit=limit * 2):
            if snap.repo_id != repo_id:
                continue
            tier = self._read_tier_meta(snap.snapshot_id) or StorageTier.WARM
            out.append(
                SnapshotSummary(
                    snapshot_id=snap.snapshot_id,
                    repo_id=snap.repo_id,
                    tier=tier,
                    produced_at=snap.produced_at,
                    data_residency=snap.data_residency,
                )
            )
            if len(out) >= limit:
                break
        return tuple(out)

    def archive_to_cold(self, snapshot_id: str) -> None:
        snapshot = self._inner.load(snapshot_id)
        self._cold_root.mkdir(parents=True, exist_ok=True)
        import gzip
        import json

        payload = json.dumps(snapshot.to_dict(), separators=(",", ":")).encode("utf-8")
        cold_path = self._cold_root / f"{snapshot_id}.json.gz"
        cold_path.write_bytes(gzip.compress(payload))
        self._write_tier_meta(snapshot, StorageTier.COLD)

    def _tier_meta_path(self, snapshot_id: str) -> Path:
        return self._tier_root / f"{snapshot_id}.tier.json"

    def _write_tier_meta(self, snapshot: IntelligenceSnapshot, tier: StorageTier) -> None:
        import json

        self._tier_root.mkdir(parents=True, exist_ok=True)
        meta = {
            "snapshot_id": snapshot.snapshot_id,
            "tier": tier.value,
            "data_residency": snapshot.data_residency,
        }
        self._tier_meta_path(snapshot.snapshot_id).write_text(
            json.dumps(meta, indent=2),
            encoding="utf-8",
        )

    def _read_tier_meta(self, snapshot_id: str) -> StorageTier | None:
        path = self._tier_meta_path(snapshot_id)
        if not path.exists():
            return None
        import json

        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
            return StorageTier(str(meta.get("tier", StorageTier.WARM.value)))
        except (json.JSONDecodeError, ValueError):
            return None
