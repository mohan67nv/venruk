"""P-03 Day-One — scan progress SSE lifecycle smoke."""

from __future__ import annotations

import asyncio

from venruk.contracts.scan_lifecycle import ScanLifecycleEvent
from venruk.platform.sse import ScanEventBroadcaster, reset_scan_event_broadcaster


def test_scan_lifecycle_events_reach_sse_subscribers() -> None:
    """Day-One minute-15: UI receives queued → running → complete via scan SSE."""
    reset_scan_event_broadcaster()
    broadcaster = ScanEventBroadcaster()
    received: list[str] = []

    async def run() -> None:
        async def consume() -> None:
            async for event in broadcaster.subscribe("default"):
                received.append(event.event_type)
                if event.event_type == "scan.completed":
                    return

        consumer = asyncio.create_task(consume())
        await asyncio.sleep(0.01)
        broadcaster.publish(
            ScanLifecycleEvent.now(
                "scan.started",
                scan_id="scan-day-one",
                repo_id="venruk",
                tenant_id="default",
                stage="discovery",
                progress_pct=0,
            )
        )
        broadcaster.publish(
            ScanLifecycleEvent.now(
                "scan.stage.completed",
                scan_id="scan-day-one",
                repo_id="venruk",
                tenant_id="default",
                stage="scanning",
                progress_pct=45,
            )
        )
        broadcaster.publish(
            ScanLifecycleEvent.now(
                "scan.completed",
                scan_id="scan-day-one",
                repo_id="venruk",
                tenant_id="default",
                stage="complete",
                progress_pct=100,
            )
        )
        await asyncio.wait_for(consumer, timeout=2.0)

    asyncio.run(run())
    assert received == ["scan.started", "scan.stage.completed", "scan.completed"]
