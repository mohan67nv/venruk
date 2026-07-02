"""MRP-12 / IR S9 — scaffold package smoke imports."""
from __future__ import annotations

import importlib


def test_experimental_packages_import() -> None:
    for module in ("venruk.saas", "venruk.autonomous", "venruk.compliance", "venruk.ecosystem"):
        pkg = importlib.import_module(module)
        assert getattr(pkg, "__experimental__", False) is True


def test_fleet_and_analytics_public_api() -> None:
    from venruk.fleet import MaterializedFleetStore
    from venruk.analytics import DORAMetrics

    assert MaterializedFleetStore is not None
    assert DORAMetrics is not None
