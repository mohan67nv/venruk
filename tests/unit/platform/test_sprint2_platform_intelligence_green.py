"""Sprint 2 — Platform Intelligence Completion (ENG-0100…0114)."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.intelligence.coordinator import get_intelligence_coordinator, reset_intelligence_coordinator
from venruk.intelligence.fleet_pattern_aggregator import reset_fleet_pattern_aggregator
from venruk.intelligence.knowledge_graph_query import query_knowledge_graph
from venruk.platform.eng_capability_registry import get_eng_capability_registry, reset_eng_capability_registry
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_fleet_pattern_aggregator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_fleet_pattern_aggregator()


def test_eng_0100_coordinator_derives_bundle_via_registry(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')
    ws = create_workspace(root, persist=False, notify_runtime=False)

    coord = get_intelligence_coordinator()
    bundle = coord.derive(ws, project_root=root)
    data = bundle.to_dict()
    assert "engineering_dna" in data["engineering"]
    assert "dora_metrics" in data["delivery"]


def test_eng_0101_0113_domain_facades(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    coord = get_intelligence_coordinator()

    security = coord.derive_domain("ENG-0103", ws)
    assert "vulnerability_summary" in security

    delivery = coord.derive_domain("ENG-0106", ws, project_root=root)
    assert delivery["dora_metrics"] is not None

    assert len(coord.list_domains()) == 13


def test_eng_0114_capability_maturity_report() -> None:
    coord = get_intelligence_coordinator()
    report = coord.capability_maturity_report(layer="platform_intelligence")
    assert report.capability_count == 15
    assert report.average_score >= 0.0
    eng_0114 = next(e for e in report.entries if e.eng_id == "ENG-0114")
    assert eng_0114.module == "venruk.intelligence.capability_intelligence"


def test_knowledge_graph_query_returns_relationships(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    result = query_knowledge_graph(ws, kind="summary")
    assert result.node_count >= 1
    payload = result.to_dict()
    assert payload["schema"] == "knowledge_graph_query/1.0"


def test_fleet_pattern_aggregator_anonymised_stats(tmp_path: Path) -> None:
    coord = get_intelligence_coordinator()
    rule_id = "secrets.generic-api-key"
    coord.record_fleet_outcome(rule_id, "fixed", project_root=tmp_path)
    coord.record_fleet_outcome(rule_id, "false_positive", project_root=tmp_path)
    stats = coord.get_fleet_stats(rule_id, project_root=tmp_path)
    assert stats.sample_size == 2
    assert stats.fix_rate == 0.5
    assert stats.false_positive_rate == 0.5

    store_file = tmp_path / ".venruk" / "store" / "fleet_pattern_stats.json"
    assert store_file.exists()
    assert "tenant" not in store_file.read_text().lower()


def test_derive_intelligence_delegates_to_coordinator(tmp_path: Path) -> None:
    from venruk.intelligence.services.bundle import derive_intelligence

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    bundle = derive_intelligence(ws, project_root=root)
    assert bundle.engineering.engineering_dna["schema"] == "engineering_dna/1.0"


def test_intelligence_registry_lists_eng_0114() -> None:
    reg = get_eng_capability_registry()
    rec = reg.get("ENG-0114")
    assert rec.status == "partial"
    assert rec.module == "venruk.intelligence.capability_intelligence"
