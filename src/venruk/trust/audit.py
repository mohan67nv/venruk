"""TF-2 Audit trail."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol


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


class AuditEmitter:
    """Central audit emitter injected at store/API boundaries."""

    def __init__(self, sink: AuditSink | None = None) -> None:
        self._sink = sink

    def emit(self, event: AuditEvent) -> None:
        if self._sink is not None:
            self._sink.emit(event)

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
