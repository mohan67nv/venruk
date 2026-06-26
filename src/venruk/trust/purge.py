"""TF-4 GDPR purge — scan erasure with audit trail."""
from __future__ import annotations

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
) -> bool:
    """
    GDPR erasure: delete scan artifact and emit audit event.

    Does not modify Gen1–Gen3 engines — store boundary only.
    """
    deleted = store.delete_scan(scan_id)
    if deleted and project_root is not None:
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
