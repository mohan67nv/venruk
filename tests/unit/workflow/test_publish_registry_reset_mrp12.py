"""MRP-12 / IR S9 — publish registry singleton reset."""
from __future__ import annotations

from venruk.workflow.publish.registry import get_publish_registry, reset_publish_registry


def test_reset_publish_registry_creates_fresh_instance() -> None:
    first = get_publish_registry()
    reset_publish_registry()
    second = get_publish_registry()
    assert first is not second
