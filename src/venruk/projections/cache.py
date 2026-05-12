"""Read Model Cache — derived view DTO cache (implementation layer)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from venruk.projections.models import ViewKind


@dataclass
class ReadModelCache:
    """
    Caches derived read models keyed by snapshot + view kind + density.

    Projection is architecture; caching is implementation.
    """

    _store: dict[str, dict[str, Any]] = field(default_factory=dict)

    @staticmethod
    def _key(snapshot_id: str, kind: ViewKind | str, density: str, tenant_id: str = "default") -> str:
        k = kind.value if isinstance(kind, ViewKind) else str(kind)
        return f"{tenant_id}:{snapshot_id}:{k}:{density}"

    def get(
        self,
        snapshot_id: str,
        kind: ViewKind | str,
        *,
        density: str = "standard",
        tenant_id: str = "default",
    ) -> dict[str, Any] | None:
        return self._store.get(self._key(snapshot_id, kind, density, tenant_id))

    def put(
        self,
        snapshot_id: str,
        kind: ViewKind | str,
        read_model: dict[str, Any],
        *,
        density: str = "standard",
        tenant_id: str = "default",
    ) -> None:
        self._store[self._key(snapshot_id, kind, density, tenant_id)] = read_model

    def invalidate(self, snapshot_id: str, *, tenant_id: str = "default") -> None:
        prefix = f"{tenant_id}:{snapshot_id}:"
        for key in list(self._store):
            if key.startswith(prefix):
                del self._store[key]

    def clear(self) -> None:
        self._store.clear()


_GLOBAL_CACHE = ReadModelCache()


def get_read_model_cache() -> ReadModelCache:
    return _GLOBAL_CACHE


def reset_read_model_cache() -> None:
    _GLOBAL_CACHE.clear()
