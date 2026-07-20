"""ENG-0713 — OS Event Bus router — unifies prior buses (Sprint 6, closes V-04)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.contracts.events import FaceEvent
from venruk.platform.event_spine import EventBusKind, EventSpineRouter, get_event_spine_router
from venruk.platform.outcome_contracts import OutcomeEvent


@dataclass
class OSEventRecord:
    event_kind: str
    bus: str
    routed: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_kind": self.event_kind,
            "bus": self.bus,
            "routed": self.routed,
            "metadata": self.metadata,
            "schema": "os_event/1.0",
        }


class OSEventRouter:
    """
    OS-level event routing across Face, Outcome, and Scan SSE boundaries.

    Sprint 1 established EventSpineRouter; Sprint 6 adds audit + unified dispatch.
    """

    ENG_ID = "ENG-0713"

    def __init__(self, spine: EventSpineRouter | None = None) -> None:
        self._spine = spine or get_event_spine_router()
        self._history: list[OSEventRecord] = []

    @property
    def route_count(self) -> int:
        return len(self._history)

    def route_face(self, event: FaceEvent) -> OSEventRecord:
        self._spine.publish_face(event)
        record = OSEventRecord(
            event_kind=event.event_type.value,
            bus=EventBusKind.FACE.value,
            metadata={"snapshot_id": event.snapshot_id},
        )
        self._history.append(record)
        return record

    def route_outcome(self, event: OutcomeEvent) -> OSEventRecord:
        self._spine.publish_outcome(event)
        record = OSEventRecord(
            event_kind=event.outcome_type,
            bus=EventBusKind.OUTCOME.value,
            metadata={"organization_id": event.organization_id},
        )
        self._history.append(record)
        return record

    def bus_module_for_kind(self, kind: EventBusKind) -> str:
        return self._spine.bus_for_kind(kind)

    def unified_buses(self) -> list[str]:
        return [
            self._spine.bus_for_kind(EventBusKind.FACE),
            self._spine.bus_for_kind(EventBusKind.SCAN_SSE),
            self._spine.bus_for_kind(EventBusKind.OUTCOME),
        ]

    def recent(self, limit: int = 20) -> list[dict[str, Any]]:
        return [r.to_dict() for r in self._history[-limit:]]
