"""FND4 — Server-Sent Events broadcaster (tenant-isolated)."""
from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from dataclasses import dataclass
from typing import Any, AsyncIterator

from venruk.contracts.scan_lifecycle import ScanLifecycleEvent


@dataclass(frozen=True)
class WorkspacePatchEvent:
    tenant_id: str
    patch: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"tenant_id": self.tenant_id, **self.patch}


class ScanEventBroadcaster:
    """In-process SSE hub — one asyncio queue per tenant."""

    def __init__(self) -> None:
        self._queues: dict[str, list[asyncio.Queue[ScanLifecycleEvent]]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def subscribe(self, tenant_id: str) -> AsyncIterator[ScanLifecycleEvent]:
        queue: asyncio.Queue[ScanLifecycleEvent] = asyncio.Queue(maxsize=256)
        async with self._lock:
            self._queues[tenant_id].append(queue)
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            async with self._lock:
                if queue in self._queues.get(tenant_id, []):
                    self._queues[tenant_id].remove(queue)

    def publish(self, event: ScanLifecycleEvent) -> None:
        for queue in list(self._queues.get(event.tenant_id, [])):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                continue

    def format_sse(self, event: ScanLifecycleEvent) -> str:
        payload = json.dumps(event.to_dict(), separators=(",", ":"))
        return f"event: {event.event_type}\ndata: {payload}\n\n"


class PatchEventBroadcaster:
    """SSE hub for workspace patch streams (P6-10)."""

    def __init__(self) -> None:
        self._queues: dict[str, list[asyncio.Queue[WorkspacePatchEvent]]] = defaultdict(list)
        self._lock = asyncio.Lock()
        self.dropped_events = 0

    async def subscribe(self, tenant_id: str) -> AsyncIterator[WorkspacePatchEvent]:
        queue: asyncio.Queue[WorkspacePatchEvent] = asyncio.Queue(maxsize=256)
        async with self._lock:
            self._queues[tenant_id].append(queue)
        try:
            while True:
                event = await queue.get()
                yield event
        finally:
            async with self._lock:
                if queue in self._queues.get(tenant_id, []):
                    self._queues[tenant_id].remove(queue)

    def publish(self, event: WorkspacePatchEvent) -> None:
        for queue in list(self._queues.get(event.tenant_id, [])):
            try:
                queue.put_nowait(event)
            except asyncio.QueueFull:
                self.dropped_events += 1

    def format_sse(self, event: WorkspacePatchEvent) -> str:
        payload = json.dumps(event.to_dict(), separators=(",", ":"))
        return f"event: workspace.patch\ndata: {payload}\n\n"


_BROADCASTER = ScanEventBroadcaster()
_PATCH_BROADCASTER = PatchEventBroadcaster()


def get_scan_event_broadcaster() -> ScanEventBroadcaster:
    return _BROADCASTER


def get_patch_event_broadcaster() -> PatchEventBroadcaster:
    return _PATCH_BROADCASTER


def reset_scan_event_broadcaster() -> None:
    global _BROADCASTER
    _BROADCASTER = ScanEventBroadcaster()


def reset_patch_event_broadcaster() -> None:
    global _PATCH_BROADCASTER
    _PATCH_BROADCASTER = PatchEventBroadcaster()


def publish_workspace_patch(tenant_id: str, patch: dict[str, Any]) -> None:
    """Bridge from ContinuousIntelligenceEngine to patch SSE subscribers."""
    get_patch_event_broadcaster().publish(WorkspacePatchEvent(tenant_id=tenant_id, patch=patch))
