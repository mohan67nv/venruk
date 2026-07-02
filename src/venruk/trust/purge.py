"""TF-4 GDPR purge — scan erasure with audit trail."""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any

from venruk.trust.audit import AuditEmitter, AuditEvent, FilesystemAuditSink


def purge_scan(
    store: Any,
    scan_id: str,
    *,
    actor: str = "admin",
    tenant_id: str = "default",
    project_root: Path | None = None,
    emit_audit: bool = True,
) -> bool:
    """
    GDPR erasure: delete scan artifact and emit audit event.

    Does not modify Gen1–Gen3 engines — store boundary only.
    """
    deleted = store.delete_scan(scan_id)
    if deleted and project_root is not None and emit_audit:
        log_path = project_root / ".venruk" / "store" / "audit.jsonl"
        emitter = AuditEmitter(FilesystemAuditSink(log_path))
        emitter.emit(
            AuditEvent(
                event_type="scan.purged",
                actor=actor,
                resource_type="scan",
                resource_id=scan_id,
                tenant_id=tenant_id,
                metadata={"reason": "gdpr_erasure"},
            )
        )
    return deleted


def purge_scans_bulk(
    store: Any,
    scan_ids: list[str] | None = None,
    *,
    actor: str = "admin",
    tenant_id: str = "default",
    project_root: Path | None = None,
) -> dict[str, Any]:
    """
    GDPR erasure at scale — delete many scans with one audit envelope (P6-6).

    When *scan_ids* is omitted, purges all scans listed in the store index.
    """
    targets = list(scan_ids) if scan_ids is not None else [m.scan_id for m in store.list_scans()]
    if hasattr(store, "_index_mgr") and hasattr(store, "_scan_path"):
        from venruk.trust.gdpr_scale import _purge_filesystem_bulk

        return _purge_filesystem_bulk(
            store,
            targets,
            actor=actor,
            tenant_id=tenant_id,
            project_root=project_root,
        )

    t0 = time.monotonic()
    deleted = 0
    for scan_id in targets:
        if purge_scan(
            store,
            scan_id,
            actor=actor,
            tenant_id=tenant_id,
            project_root=None,
            emit_audit=False,
        ):
            deleted += 1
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
