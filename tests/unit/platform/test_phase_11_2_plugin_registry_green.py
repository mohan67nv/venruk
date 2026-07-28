"""Phase 11.2 — ENG-0009 Plugin Registry register/resolve + bad plugin isolation."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from venruk.core.exceptions import PluginError
from venruk.core.models import Finding, ScanContext
from venruk.plugins.base import BaseScannerPlugin
from venruk.plugins.loader import load_plugins
from venruk.plugins.platform_registry import (
    PlatformPluginRegistry,
    get_platform_plugin_registry,
    reset_platform_plugin_registry,
)
from venruk.plugins.registry import PluginRegistry, reset_registry


class _GoodPlugin(BaseScannerPlugin):
    _name = "good-plugin"
    _version = "1.0.0"
    _description = "Valid plugin for isolation test"
    _categories = ["security"]
    _supported_languages = ["python"]

    def scan(self, context: ScanContext) -> list[Finding]:
        return []


class _BadPluginStub:
    """Deliberately invalid — does not implement ScannerPlugin."""

    name = "bad-plugin"
    version = "0.0.1"


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_platform_plugin_registry()
    reset_registry()
    yield
    reset_platform_plugin_registry()
    reset_registry()


def test_platform_plugin_registry_register_and_resolve() -> None:
    inner = PluginRegistry()
    registry = PlatformPluginRegistry(inner=inner)
    good = _GoodPlugin()
    reg = registry.register(good)

    assert reg.name == "good-plugin"
    assert reg.version == "1.0.0"
    assert registry.get("good-plugin") is good
    assert len(registry.audit_trail()) == 1


def test_platform_plugin_registry_lists_registrations() -> None:
    registry = get_platform_plugin_registry()
    registry.ensure_loaded(builtins_only=True)
    registrations = registry.list_registrations()
    assert len(registrations) >= 5
    assert all(r.name and r.version for r in registrations)


def test_bad_plugin_isolation_stub_does_not_break_registry() -> None:
    """Invalid plugin rejected; good plugins remain loadable."""
    inner = PluginRegistry()
    inner.register(_GoodPlugin())
    with pytest.raises(PluginError, match="does not implement"):
        inner.register(_BadPluginStub())  # type: ignore[arg-type]
    assert inner.count == 1
    assert inner.get("good-plugin").name == "good-plugin"


def test_bad_entry_point_isolated_during_load(monkeypatch) -> None:
    """Loader skips failing entry points without aborting other plugins."""
    registry = PluginRegistry()
    good_ep = MagicMock()
    good_ep.name = "good-entry"
    good_ep.load.return_value = _GoodPlugin

    bad_ep = MagicMock()
    bad_ep.name = "bad-entry"
    bad_ep.load.side_effect = RuntimeError("broken plugin")

    monkeypatch.setattr(
        "venruk.plugins.loader.entry_points",
        lambda group: [bad_ep, good_ep] if group == "venruk.plugins" else [],
    )
    load_plugins(registry)
    assert registry.count == 1
    assert "good-plugin" in registry
