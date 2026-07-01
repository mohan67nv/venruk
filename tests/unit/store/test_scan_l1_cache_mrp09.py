"""MRP-09 / IF IS7 — scan artifact L1 cache."""
from __future__ import annotations

from venruk.store._scan_cache import ScanArtifactCache


def test_scan_cache_lru_eviction() -> None:
    cache: ScanArtifactCache[str] = ScanArtifactCache(max_entries=2)
    cache.put("a", "artifact-a")
    cache.put("b", "artifact-b")
    cache.put("c", "artifact-c")
    assert cache.get("a") is None
    assert cache.get("b") == "artifact-b"
    assert cache.get("c") == "artifact-c"


def test_scan_cache_invalidate() -> None:
    cache: ScanArtifactCache[int] = ScanArtifactCache(max_entries=4)
    cache.put("scan-1", 1)
    cache.invalidate("scan-1")
    assert cache.get("scan-1") is None
