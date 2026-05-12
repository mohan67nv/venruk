"""Face event bus — cache invalidation on canonical events."""
from __future__ import annotations

from venruk.contracts.events import FaceEvent, FaceEventType
from venruk.projections.cache import ReadModelCache, get_read_model_cache


class FaceEventBus:
    """Dispatch Face events to invalidation handlers."""

    def __init__(self, cache: ReadModelCache | None = None) -> None:
        self._cache = cache or get_read_model_cache()
        self._handlers: dict[FaceEventType, tuple] = {
            FaceEventType.SNAPSHOT_PERSISTED: (self._invalidate_snapshot,),
            FaceEventType.INTELLIGENCE_DERIVED: (self._invalidate_snapshot,),
            FaceEventType.PROJECTION_BUILT: (),
        }

    def publish(self, event: FaceEvent) -> None:
        for handler in self._handlers.get(event.event_type, ()):
            handler(event)

    def _invalidate_snapshot(self, event: FaceEvent) -> None:
        self._cache.invalidate(event.snapshot_id, tenant_id=event.tenant_id)


_BUS = FaceEventBus()


def get_face_event_bus() -> FaceEventBus:
    return _BUS


def reset_face_event_bus() -> None:
    global _BUS
    _BUS = FaceEventBus()
