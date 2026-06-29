"""Plugin loader parity — dev fallback matches pyproject entry points (MRP-03 / IR S2)."""

from __future__ import annotations

from importlib.metadata import entry_points

from venruk.plugins.loader import load_builtin_plugins
from venruk.plugins.registry import get_registry, reset_registry


def test_builtin_plugins_match_entry_points() -> None:
    eps = entry_points(group="venruk.plugins")
    expected = {ep.name for ep in eps}

    reset_registry()
    reg = load_builtin_plugins(get_registry())
    loaded = set(reg.all_plugins.keys())

    assert expected <= loaded, f"missing from builtin fallback: {expected - loaded}"
