"""Unit tests — Scanner metadata registry (Sprint P5-2)."""
from __future__ import annotations

import time

from venruk.plugins.loader import load_builtin_plugins
from venruk.plugins.metadata import get_scanner_metadata_registry
from venruk.plugins.registry import get_registry


def test_metadata_registry_builds_from_plugins() -> None:
    registry = get_registry()
    load_builtin_plugins(registry)
    meta_reg = get_scanner_metadata_registry()
    start = time.perf_counter()
    count = meta_reg.build_from_plugins(force=True)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert count >= 7
    assert elapsed_ms < 200, f"Metadata build took {elapsed_ms:.1f}ms (budget 200ms)"


def test_sast_metadata_capabilities() -> None:
    registry = get_registry()
    load_builtin_plugins(registry)
    meta = get_scanner_metadata_registry().get("sast")
    assert meta.security_capable
    assert "python" in meta.supported_languages or meta.ecosystems
    assert meta.rule_count >= 60


def test_sbom_plugin_metadata() -> None:
    registry = get_registry()
    load_builtin_plugins(registry)
    meta = get_scanner_metadata_registry().get("sbom")
    assert meta.sbom_capable
    assert meta.dependency_scanning


def test_lookup_by_language() -> None:
    registry = get_registry()
    load_builtin_plugins(registry)
    meta_reg = get_scanner_metadata_registry()
    meta_reg.build_from_plugins(force=True)
    hits = meta_reg.lookup_by_language("python")
    names = {m.name for m in hits}
    assert "sast" in names or "quality" in names


def test_metadata_to_dict_roundtrip_fields() -> None:
    registry = get_registry()
    load_builtin_plugins(registry)
    meta = get_scanner_metadata_registry().get("dependencies")
    d = meta.to_dict()
    assert "dependency_scanning" in d
    assert "license_scanning" in d
    assert "sbom_capable" in d
    assert "execution_requirements" in d
