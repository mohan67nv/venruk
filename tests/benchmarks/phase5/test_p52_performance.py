"""P5-2 performance validation — foundation modules."""
from __future__ import annotations

import time

import pytest

from venruk.plugins.loader import load_builtin_plugins
from venruk.plugins.metadata import get_scanner_metadata_registry
from venruk.plugins.registry import get_registry
from venruk.scanners.rulepack.loader import RulePackLoader
from venruk.scanners.rulepack import reset_rulepack_registry
from venruk.sbom import SBOMExporter, SBOMFormat, build_sbom_from_dependencies
from venruk.sbom.models import SBOMComponent


@pytest.mark.phase5_sla
def test_rulepack_load_under_500ms() -> None:
    reset_rulepack_registry()
    loader = RulePackLoader()
    start = time.perf_counter()
    loader.discover_and_load()
    ms = (time.perf_counter() - start) * 1000
    assert ms < 500, f"Rule load {ms:.1f}ms exceeds 500ms budget"
    assert loader.registry.total_rules == 18


@pytest.mark.phase5_sla
def test_scanner_metadata_discovery_under_200ms() -> None:
    reg = get_registry()
    load_builtin_plugins(reg)
    meta = get_scanner_metadata_registry()
    start = time.perf_counter()
    meta.build_from_plugins(force=True)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 200, f"Metadata build {ms:.1f}ms exceeds 200ms budget"
    assert meta.get("sbom").sbom_capable


@pytest.mark.phase5_sla
def test_sbom_export_under_100ms() -> None:
    components = [SBOMComponent(name="requests", version="2.28.0")]
    doc = build_sbom_from_dependencies(__import__("pathlib").Path("."), components)
    start = time.perf_counter()
    SBOMExporter().export(doc, SBOMFormat.CYCLONEDX)
    ms = (time.perf_counter() - start) * 1000
    assert ms < 100, f"SBOM export {ms:.1f}ms exceeds 100ms budget"
