"""P6-6 — fast scan seeding and bulk purge for GDPR scale benchmarks."""
from __future__ import annotations

import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.store._models import ScanManifest, StoreIndex


def seed_benchmark_scans(store: Any, count: int, *, prefix: str = "gdpr") -> int:
    """
    Seed *count* minimal scan artifacts with a single index write.

    Benchmark-only helper — skips per-scan audit and integrity side effects.
    """
    if not hasattr(store, "scans_dir") or not hasattr(store, "_index_mgr"):
        raise TypeError("seed_benchmark_scans requires FilesystemStore")

    store.scans_dir.mkdir(parents=True, exist_ok=True)
    index = StoreIndex()
    now = datetime.now(UTC)

    for i in range(count):
        scan_id = f"{prefix}-{i:05d}"
        manifest = ScanManifest(
            scan_id=scan_id,
            timestamp=now,
            project_name="gdpr-bench",
            findings_count=0,
        )
        artifact = {
            "artifact_version": "scan_artifact.v1",
            "manifest": manifest.to_dict(),
            "scan_result": {
                "scan_id": scan_id,
                "project_name": "gdpr-bench",
                "findings": [],
            },
        }
        path = store.scans_dir / f"{scan_id}.json"
        path.write_text(json.dumps(artifact), encoding="utf-8")
        index.add(manifest)

    store._index_mgr.save(index)
    latest = index.latest
    if latest is not None:
        store._index_mgr._update_latest(latest.scan_id)
    return count


def _purge_filesystem_bulk(
    store: Any,
    targets: list[str],
    *,
    actor: str,
    tenant_id: str,
    project_root: Path | None,
) -> dict[str, Any]:
    from venruk.trust.audit import AuditEmitter, AuditEvent, FilesystemAuditSink

    t0 = time.monotonic()
    target_set = set(targets)
    deleted = 0
    for scan_id in target_set:
        path = store._scan_path(scan_id)
        if path.exists():
            path.unlink()
            deleted += 1

    store._index_mgr.save(StoreIndex())
    latest_path = store._index_mgr._latest_path
    if latest_path.exists():
        latest_path.unlink(missing_ok=True)
    if hasattr(store, "_scan_cache"):
        store._scan_cache.invalidate(None)

    elapsed = time.monotonic() - t0
    if deleted and project_root is not None:
        log_path = project_root / ".venruk" / "store" / "audit.jsonl"
        emitter = AuditEmitter(FilesystemAuditSink(log_path))
        emitter.emit(
            AuditEvent(
                event_type="scan.bulk_purged",
                actor=actor,
                resource_type="scan",
                resource_id=f"bulk-{deleted}",
                tenant_id=tenant_id,
                metadata={
                    "reason": "gdpr_erasure",
                    "requested": len(targets),
                    "deleted": deleted,
                    "wall_time_seconds": round(elapsed, 3),
                },
            )
        )

    return {
        "requested": len(targets),
        "deleted": deleted,
        "wall_time_seconds": round(elapsed, 3),
    }
