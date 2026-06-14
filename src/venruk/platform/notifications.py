"""FND5 — notification model, store, triggers, and in-process delivery."""
from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from enum import Enum
from pathlib import Path
from typing import Any, Literal


class NotificationTrigger(str, Enum):
    SCAN_COMPLETED = "scan.completed"
    NEW_CRITICAL_FINDING = "finding.critical.introduced"
    REGRESSION = "finding.regressed"
    SLO_BREACH = "slo.breached"
    POLICY_VIOLATION = "policy.violated"
    SCAN_FAILED = "scan.failed"
    STALE_DATA = "snapshot.stale"
    RECALL_REGRESSION = "benchmark.recall.regression"


NotificationStatus = Literal["unread", "read"]


@dataclass
class Notification:
    notification_id: str
    tenant_id: str
    trigger: str
    title: str
    body: str
    created_at: str
    status: NotificationStatus = "unread"
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "notification_id": self.notification_id,
            "tenant_id": self.tenant_id,
            "trigger": self.trigger,
            "title": self.title,
            "body": self.body,
            "created_at": self.created_at,
            "status": self.status,
            "metadata": dict(self.metadata),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Notification:
        return cls(
            notification_id=str(data["notification_id"]),
            tenant_id=str(data.get("tenant_id", "default")),
            trigger=str(data.get("trigger", "")),
            title=str(data.get("title", "")),
            body=str(data.get("body", "")),
            created_at=str(data.get("created_at", "")),
            status=str(data.get("status", "unread")),  # type: ignore[arg-type]
            metadata=dict(data.get("metadata", {})),
        )


class NotificationStore:
    """Filesystem-backed append-only notification log."""

    def __init__(self, project_root: Path | str) -> None:
        self._path = Path(project_root).resolve() / ".venruk" / "store" / "notifications.jsonl"
        self._lock = threading.Lock()

    def append(self, notification: Notification) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            with open(self._path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(notification.to_dict()) + "\n")

    def list_recent(
        self,
        *,
        tenant_id: str | None = None,
        limit: int = 50,
        cursor: str | None = None,
    ) -> tuple[list[Notification], str | None]:
        if not self._path.exists():
            return [], None
        rows: list[Notification] = []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                n = Notification.from_dict(json.loads(line))
            except (json.JSONDecodeError, KeyError):
                continue
            if tenant_id is not None and n.tenant_id != tenant_id:
                continue
            rows.append(n)
        rows = list(reversed(rows))
        if cursor:
            ids = [n.notification_id for n in rows]
            if cursor in ids:
                rows = rows[ids.index(cursor) + 1:]
        page = rows[:limit]
        next_cursor = page[-1].notification_id if len(rows) > limit and page else None
        return page, next_cursor

    def mark_read(self, notification_id: str) -> bool:
        if not self._path.exists():
            return False
        lines = self._path.read_text(encoding="utf-8").splitlines()
        updated = False
        new_lines: list[str] = []
        for line in lines:
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                new_lines.append(line)
                continue
            if data.get("notification_id") == notification_id:
                data["status"] = "read"
                updated = True
            new_lines.append(json.dumps(data))
        if updated:
            with self._lock:
                self._path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        return updated

    def mark_all_read(self, tenant_id: str) -> int:
        if not self._path.exists():
            return 0
        lines = self._path.read_text(encoding="utf-8").splitlines()
        count = 0
        new_lines: list[str] = []
        for line in lines:
            if not line.strip():
                continue
            try:
                data = json.loads(line)
            except json.JSONDecodeError:
                new_lines.append(line)
                continue
            if data.get("tenant_id") == tenant_id and data.get("status") == "unread":
                data["status"] = "read"
                count += 1
            new_lines.append(json.dumps(data))
        if count:
            with self._lock:
                self._path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
        return count


class NotificationEngine:
    """Evaluate scan lifecycle events and create notifications."""

    def __init__(self, store: NotificationStore) -> None:
        self._store = store

    def on_scan_event(
        self,
        *,
        trigger: NotificationTrigger,
        tenant_id: str,
        scan_id: str,
        repo_id: str,
        finding_count: int = 0,
        critical_count: int = 0,
        metadata: dict[str, Any] | None = None,
    ) -> Notification | None:
        import uuid

        title, body = self._build_message(
            trigger=trigger,
            scan_id=scan_id,
            repo_id=repo_id,
            finding_count=finding_count,
            critical_count=critical_count,
        )
        if title is None:
            return None
        notification = Notification(
            notification_id=f"notif-{uuid.uuid4().hex[:12]}",
            tenant_id=tenant_id,
            trigger=trigger.value,
            title=title,
            body=body,
            created_at=datetime.now(UTC).isoformat(),
            metadata=metadata or {
                "scan_id": scan_id,
                "repo_id": repo_id,
            },
        )
        self._store.append(notification)
        return notification

    @staticmethod
    def _build_message(
        *,
        trigger: NotificationTrigger,
        scan_id: str,
        repo_id: str,
        finding_count: int,
        critical_count: int,
    ) -> tuple[str | None, str]:
        if trigger == NotificationTrigger.SCAN_COMPLETED:
            return (
                f"Scan completed — {repo_id}",
                f"{finding_count} findings ({critical_count} critical). scan_id={scan_id}",
            )
        if trigger == NotificationTrigger.SCAN_FAILED:
            return f"Scan failed — {repo_id}", f"scan_id={scan_id}"
        if trigger == NotificationTrigger.NEW_CRITICAL_FINDING:
            return (
                f"New critical finding — {repo_id}",
                f"{critical_count} new critical finding(s). scan_id={scan_id}",
            )
        if trigger == NotificationTrigger.REGRESSION:
            return (
                f"Finding regressed — {repo_id}",
                f"Severity increased on {finding_count} finding(s). scan_id={scan_id}",
            )
        if trigger == NotificationTrigger.STALE_DATA:
            return f"Stale data — {repo_id}", "Scan has not run recently. Workspace data may be outdated."
        if trigger == NotificationTrigger.SLO_BREACH:
            return f"SLO breach — {repo_id}", "A platform SLO target has been missed."
        if trigger == NotificationTrigger.POLICY_VIOLATION:
            return f"Policy violation — {repo_id}", f"{finding_count} policy violation(s) detected."
        return None, ""
