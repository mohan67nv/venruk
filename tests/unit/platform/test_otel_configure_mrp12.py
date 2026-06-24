"""MRP-12 / GATE-C1 — OpenTelemetry env configuration."""
from __future__ import annotations

from venruk.platform.observability import configure_otel_from_env, otel_enabled_from_env


def test_otel_disabled_by_default(monkeypatch) -> None:
    monkeypatch.delenv("VENRUK_OTEL_ENABLED", raising=False)
    assert otel_enabled_from_env() is False
    assert configure_otel_from_env() is False


def test_otel_enabled_without_sdk(monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_OTEL_ENABLED", "1")
    assert otel_enabled_from_env() is True
    assert configure_otel_from_env() is True
