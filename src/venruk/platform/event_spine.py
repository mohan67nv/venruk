"""ENG-0006 — unified event spine router (boundary adapter)."""
from __future__ import annotations

from enum import Enum

from venruk.contracts.event_bus import FaceEventBus, get_face_event_bus
from venruk.contracts.events import FaceEvent
from venruk.platform.event_bus import OutcomeEventBus, get_outcome_event_bus
from venruk.platform.outcome_contracts import OutcomeEvent


class EventBusKind(str, Enum):
    """Canonical event bus boundaries — see EVENT_SPINE_SPECIFICATION.md."""

    FACE = "face"
    SCAN_SSE = "scan_sse"
    OUTCOME = "outcome"


class EventSpineRouter:
    """
    Routes events to the correct bus without merging implementations.

    Sprint 1: adapter + boundary enforcement only (Sprint 6 adds OS routing).
    """

    def __init__(
        self,
        face_bus: FaceEventBus | None = None,
        outcome_bus: OutcomeEventBus | None = None,
    ) -> None:
        self._face = face_bus or get_face_event_bus()
        self._outcome = outcome_bus or get_outcome_event_bus()

    def publish_face(self, event: FaceEvent) -> None:
        self._face.publish(event)

    def publish_outcome(self, event: OutcomeEvent) -> None:
        self._outcome.publish(event)

    def bus_for_kind(self, kind: EventBusKind) -> str:
        mapping = {
            EventBusKind.FACE: "venruk.contracts.event_bus.FaceEventBus",
            EventBusKind.SCAN_SSE: "venruk.platform.sse",
            EventBusKind.OUTCOME: "venruk.platform.event_bus.OutcomeEventBus",
        }
        return mapping[kind]


_router: EventSpineRouter | None = None


def get_event_spine_router() -> EventSpineRouter:
    global _router
    if _router is None:
        _router = EventSpineRouter()
    return _router


def reset_event_spine_router() -> None:
    global _router
    _router = None
