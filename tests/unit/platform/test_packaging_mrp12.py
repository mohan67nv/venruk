"""MRP-12 / IR S10 — packaging extras documented in pyproject."""
from __future__ import annotations

from pathlib import Path


def test_pyproject_declares_sbom_and_observability_extras() -> None:
    text = Path("pyproject.toml").read_text(encoding="utf-8")
    assert "sbom = [" in text
    assert "cyclonedx-bom" in text
    assert "observability = [" in text
    assert "opentelemetry-sdk" in text
    assert "venruk[ai,dashboard,treesitter,sbom,observability,dev]" in text


def test_dual_frontend_documented() -> None:
    doc = Path("docs/engineering/PACKAGING.md").read_text(encoding="utf-8")
    assert "web/" in doc
    assert "frontend/" in doc
