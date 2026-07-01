"""In-process event bus — MRP-08 / AR AS9 (queue adapter in Phase 6)."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from threading import Lock
from typing import Any

from venruk.platform.outcome_contracts import OutcomeEvent

OutcomeHandler = Callable[[OutcomeEvent], None]


class OutcomeEventBus:
    """Thread-safe pub/sub for outcome ingestion events."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[OutcomeHandler]] = defaultdict(list)
        self._lock = Lock()

    def subscribe(self, event_type: str, handler: OutcomeHandler) -> None:
        with self._lock:
            self._handlers[event_type].append(handler)

    def publish(self, event: OutcomeEvent) -> None:
        with self._lock:
            handlers = list(self._handlers.get(event.outcome_type, []))
            handlers.extend(self._handlers.get("*", []))
        for handler in handlers:
            handler(event)

    def clear(self) -> None:
        with self._lock:
            self._handlers.clear()


_default_bus: OutcomeEventBus | None = None


def get_outcome_event_bus() -> OutcomeEventBus:
    global _default_bus
    if _default_bus is None:
        _default_bus = OutcomeEventBus()
    return _default_bus


def reset_outcome_event_bus() -> None:
    """Test helper — reset singleton bus."""
    global _default_bus
    _default_bus = None
