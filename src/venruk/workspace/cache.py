"""Workspace build cache — MRP-09 / IF IS7."""
from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.workspace.models import EngineeringWorkspace


def _default_ttl() -> float:
    return float(os.environ.get("VENRUK_WORKSPACE_CACHE_TTL_S", "60"))


@dataclass
class _CacheEntry:
    workspace: EngineeringWorkspace
    built_at: float


@dataclass
class WorkspaceBuildCache:
    """In-memory TTL cache for orchestrator workspace builds (Redis optional later)."""

    ttl_s: float = field(default_factory=_default_ttl)
    _entries: dict[str, _CacheEntry] = field(default_factory=dict)
    _lock: Lock = field(default_factory=Lock)

    def _key(self, project_root: Path, *, scan_mode: str) -> str:
        return f"{project_root.resolve()}::{scan_mode}"

    def get(self, project_root: Path, *, scan_mode: str = "quick") -> EngineeringWorkspace | None:
        key = self._key(project_root, scan_mode=scan_mode)
        now = time.monotonic()
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            if now - entry.built_at > self.ttl_s:
                self._entries.pop(key, None)
                return None
            return entry.workspace

    def set(
        self,
        project_root: Path,
        workspace: EngineeringWorkspace,
        *,
        scan_mode: str = "quick",
    ) -> None:
        key = self._key(project_root, scan_mode=scan_mode)
        with self._lock:
            self._entries[key] = _CacheEntry(workspace=workspace, built_at=time.monotonic())

    def invalidate(self, project_root: Path | str | None = None) -> None:
        with self._lock:
            if project_root is None:
                self._entries.clear()
                return
            prefix = f"{Path(project_root).resolve()}::"
            for key in list(self._entries):
                if key.startswith(prefix):
                    self._entries.pop(key, None)

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {"entries": len(self._entries)}


_default_cache: WorkspaceBuildCache | None = None


def get_workspace_build_cache() -> WorkspaceBuildCache:
    global _default_cache
    if _default_cache is None:
        _default_cache = WorkspaceBuildCache()
        _register_invalidation_hooks(_default_cache)
    return _default_cache


def reset_workspace_build_cache() -> None:
    global _default_cache
    _default_cache = None


def _register_invalidation_hooks(cache: WorkspaceBuildCache) -> None:
    try:
        from venruk.workspace.runtime import RuntimeEventType, get_runtime_registry

        registry = get_runtime_registry()

        def _invalidate_from_event(event) -> None:
            root = event.payload.get("project_root")
            if root:
                cache.invalidate(root)
            else:
                cache.invalidate()

        registry.subscribe(RuntimeEventType.CACHE_INVALIDATED, _invalidate_from_event)
        registry.subscribe(RuntimeEventType.WORKSPACE_REFRESH, _invalidate_from_event)
    except Exception:
        pass
