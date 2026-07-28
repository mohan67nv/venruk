"""Phase 11.2 — ENG-0010 Scanner Registry lists scanners via get_scanner_registry."""
from __future__ import annotations

import pytest

from venruk.plugins.registry import reset_registry
from venruk.plugins.platform_registry import reset_platform_plugin_registry
from venruk.scanners.registry import get_scanner_registry, reset_scanner_registry


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_scanner_registry()
    reset_platform_plugin_registry()
    reset_registry()
    yield
    reset_scanner_registry()
    reset_platform_plugin_registry()
    reset_registry()


def test_get_scanner_registry_lists_builtin_scanners() -> None:
    scanners = get_scanner_registry().list_all()
    assert len(scanners) >= 5
    names = {s.name for s in scanners}
    assert "secrets" in names or "sast" in names
    assert all(s.eng_id == "ENG-0010" for s in scanners)
    assert all(s.certification == "builtin" for s in scanners)


def test_scanner_registry_get_by_name() -> None:
    registry = get_scanner_registry()
    scanners = registry.list_all()
    first = scanners[0]
    resolved = registry.get(first.name)
    assert resolved.name == first.name
    assert resolved.version == first.version
