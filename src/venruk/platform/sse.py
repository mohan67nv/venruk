"""FND4 — Server-Sent Events broadcaster (tenant-isolated)."""
from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from typing import AsyncIterator

from venruk.contracts.scan_lifecycle import ScanLifecycleEvent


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


_BROADCASTER = ScanEventBroadcaster()


def get_scan_event_broadcaster() -> ScanEventBroadcaster:
    return _BROADCASTER


def reset_scan_event_broadcaster() -> None:
    global _BROADCASTER
    _BROADCASTER = ScanEventBroadcaster()
