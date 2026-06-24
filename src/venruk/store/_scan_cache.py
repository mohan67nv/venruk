"""L1 scan artifact cache — MRP-09 / IF IS7."""
from __future__ import annotations

from collections import OrderedDict
from threading import Lock
from typing import TYPE_CHECKING, Generic, TypeVar

if TYPE_CHECKING:
    pass

T = TypeVar("T")


class ScanArtifactCache(Generic[T]):
    """Thread-safe LRU cache for deserialized scan artifacts."""

    def __init__(self, max_entries: int = 32) -> None:
        self._max_entries = max_entries
        self._entries: OrderedDict[str, T] = OrderedDict()
        self._lock = Lock()

    def get(self, scan_id: str) -> T | None:
        with self._lock:
            value = self._entries.get(scan_id)
            if value is not None:
                self._entries.move_to_end(scan_id)
            return value

    def put(self, scan_id: str, value: T) -> None:
        with self._lock:
            self._entries[scan_id] = value
            self._entries.move_to_end(scan_id)
            while len(self._entries) > self._max_entries:
                self._entries.popitem(last=False)

    def invalidate(self, scan_id: str | None = None) -> None:
        with self._lock:
            if scan_id is None:
                self._entries.clear()
            else:
                self._entries.pop(scan_id, None)

    @property
    def size(self) -> int:
        with self._lock:
            return len(self._entries)
