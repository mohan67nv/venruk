"""Runtime integration framework — notifications and sync (Wave B)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum
from typing import Any, Callable

from venruk.workspace.models import EngineeringWorkspace, RuntimeStatus


class RuntimeEventType(str, Enum):
    WORKSPACE_CREATED = "workspace_created"
    WORKSPACE_REFRESH = "workspace_refresh"
    CACHE_INVALIDATED = "cache_invalidated"
    REVIEW_UPDATED = "review_updated"


@dataclass(frozen=True)
class RuntimeEvent:
    event_type: RuntimeEventType
    workspace_id: str
    payload: dict[str, Any] = field(default_factory=dict)
    produced_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class RuntimeSyncRegistry:
    """Framework for background refresh and event propagation."""

    def __init__(self) -> None:
        self._handlers: dict[RuntimeEventType, list[Callable[[RuntimeEvent], None]]] = {}
        self._events: list[RuntimeEvent] = []
        self._cache_valid = True

    def subscribe(
        self,
        event_type: RuntimeEventType,
        handler: Callable[[RuntimeEvent], None],
    ) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def emit(self, event: RuntimeEvent) -> None:
        self._events.append(event)
        for handler in self._handlers.get(event.event_type, []):
            try:
                handler(event)
            except Exception:
                continue

    def invalidate_cache(self, workspace_id: str) -> None:
        self._cache_valid = False
        self.emit(
            RuntimeEvent(
                event_type=RuntimeEventType.CACHE_INVALIDATED,
                workspace_id=workspace_id,
            )
        )

    def notify_workspace_created(self, workspace: EngineeringWorkspace) -> None:
        self.emit(
            RuntimeEvent(
                event_type=RuntimeEventType.WORKSPACE_CREATED,
                workspace_id=workspace.workspace_id,
                payload={"repo_id": workspace.repo_id, "scan_id": workspace.scan_id},
            )
        )

    def sync_status(self, workspace: EngineeringWorkspace) -> RuntimeStatus:
        return RuntimeStatus(
            last_sync_at=datetime.now(UTC),
            cache_valid=self._cache_valid,
            pending_refresh=not self._cache_valid,
            event_count=len(self._events),
        )


_global_runtime: RuntimeSyncRegistry | None = None


def get_runtime_registry() -> RuntimeSyncRegistry:
    global _global_runtime
    if _global_runtime is None:
        _global_runtime = RuntimeSyncRegistry()
    return _global_runtime


def reset_runtime_registry() -> None:
    global _global_runtime
    _global_runtime = None
