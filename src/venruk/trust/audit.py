"""TF-2 Audit trail."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Protocol

WorkspaceAccessEventType = Literal[
    "workspace.view.accessed",
    "scan_report.exported",
    "scan.triggered",
    "finding.transition",
    "break_glass.accessed",
    "tenant.access.denied",
]


@dataclass(frozen=True)
class AuditEvent:
    """Immutable audit event (SOC2 CC7)."""

    event_type: str
    actor: str
    resource_type: str
    resource_id: str
    tenant_id: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class WorkspaceAccessEvent:
    """Every workspace view load is logged (FND3)."""

    event_type: WorkspaceAccessEventType
    actor: str
    tenant_id: str
    repo_id: str
    view_kind: str | None
    export_format: str | None
    ip_address: str | None
    user_agent: str | None
    timestamp: str

    def to_audit_event(self) -> AuditEvent:
        return AuditEvent(
            event_type=self.event_type,
            actor=self.actor,
            resource_type="workspace",
            resource_id=self.repo_id,
            tenant_id=self.tenant_id,
            metadata={
                "view_kind": self.view_kind,
                "export_format": self.export_format,
                "ip_address": self.ip_address,
                "user_agent": self.user_agent,
            },
            timestamp=datetime.fromisoformat(self.timestamp.replace("Z", "+00:00")),
        )


def hash_ip_address(ip_address: str | None) -> str | None:
    if not ip_address:
        return None
    digest = hashlib.sha256(ip_address.encode()).hexdigest()
    return f"sha256:{digest[:16]}"


class AuditSink(Protocol):
    def emit(self, event: AuditEvent) -> None: ...


class FilesystemAuditSink:
    """Append-only JSONL audit log."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, event: AuditEvent) -> None:
        line = json.dumps(asdict(event), default=str)
        with open(self.log_path, "a") as f:
            f.write(line + "\n")


def audit_event_with_attribution(
    event: AuditEvent,
    **attribution_kwargs: Any,
) -> AuditEvent:
    """Attach INTEL-B2-1 attribution envelope to audit metadata."""
    if not attribution_kwargs:
        return event
    from venruk.platform.intel_b2 import attach_attribution, build_attribution_envelope

    attribution = build_attribution_envelope(**attribution_kwargs)
    return replace(
        event,
        metadata=attach_attribution(dict(event.metadata), attribution),
    )


class AuditEmitter:
    """Central audit emitter injected at store/API boundaries."""

    def __init__(self, sink: AuditSink | None = None) -> None:
        self._sink = sink

    def emit(self, event: AuditEvent) -> None:
        if self._sink is not None:
            self._sink.emit(event)

    def emit_attributed(self, event: AuditEvent, **attribution_kwargs: Any) -> None:
        """Emit audit event with optional INTEL-B2-1 attribution envelope."""
        self.emit(audit_event_with_attribution(event, **attribution_kwargs))

    def scan_created(self, scan_id: str, actor: str = "system", **meta: Any) -> None:
        self.emit(
            AuditEvent(
                event_type="scan.created",
                actor=actor,
                resource_type="scan",
                resource_id=scan_id,
                metadata=meta,
            )
        )

    def context_loaded(self, scan_id: str, actor: str = "system") -> None:
        self.emit(
            AuditEvent(
                event_type="context.loaded",
                actor=actor,
                resource_type="scan",
                resource_id=scan_id,
            )
        )

    def workspace_accessed(
        self,
        *,
        actor: str,
        tenant_id: str,
        repo_id: str,
        view_kind: str | None = None,
        export_format: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        event_type: WorkspaceAccessEventType = "workspace.view.accessed",
    ) -> None:
        event = WorkspaceAccessEvent(
            event_type=event_type,
            actor=actor,
            tenant_id=tenant_id,
            repo_id=repo_id,
            view_kind=view_kind,
            export_format=export_format,
            ip_address=hash_ip_address(ip_address),
            user_agent=user_agent,
            timestamp=datetime.now(UTC).isoformat(),
        )
        self.emit(event.to_audit_event())

    def tenant_access_denied(
        self,
        *,
        actor: str,
        tenant_id: str,
        resource_tenant_id: str,
        path: str,
        ip_address: str | None = None,
    ) -> None:
        self.workspace_accessed(
            actor=actor,
            tenant_id=tenant_id,
            repo_id=resource_tenant_id,
            view_kind=path,
            ip_address=ip_address,
            event_type="tenant.access.denied",
        )


def workspace_audit_emitter(project_root: Path | str) -> AuditEmitter:
    log_path = Path(project_root).resolve() / ".venruk" / "store" / "workspace_access_audit.jsonl"
    return AuditEmitter(FilesystemAuditSink(log_path))


def read_audit_events(log_path: Path, *, tenant_id: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    if not log_path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in log_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if tenant_id is not None and row.get("tenant_id") != tenant_id:
            continue
        rows.append(row)
    return rows[-limit:]
