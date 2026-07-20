"""Part 03 Intelligence — MVP completeness: all 13 domains reachable via coordinator."""
from __future__ import annotations

from pathlib import Path

import pytest

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.intelligence.coordinator import (
    get_intelligence_coordinator,
    reset_intelligence_coordinator,
)
from venruk.intelligence.domains.registry import INTELLIGENCE_DOMAINS
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.workspace import create_workspace

_DOMAIN_IDS = tuple(d.eng_id for d in INTELLIGENCE_DOMAINS)


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()


def _workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("import os\npassword = 'secret'\neval(os.environ['X'])\n")
    return create_workspace(root, persist=False, notify_runtime=False), root


def test_all_thirteen_domains_registered() -> None:
    assert len(_DOMAIN_IDS) == 13
    assert _DOMAIN_IDS[0] == "ENG-0101"
    assert _DOMAIN_IDS[-1] == "ENG-0113"


@pytest.mark.parametrize("eng_id", _DOMAIN_IDS)
def test_domain_reachable_via_coordinator(eng_id: str, tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    coord = get_intelligence_coordinator()
    result = coord.derive_domain(eng_id, ws, project_root=root, trend_series={})
    assert isinstance(result, dict)
    assert result  # non-empty


def test_bundle_and_domains_consistent(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    coord = get_intelligence_coordinator()
    bundle = coord.derive(ws, project_root=root)
    assert bundle.repository is not None
    # ENG-0101 domain view and bundle repository agree on repo summary presence
    repo_domain = coord.derive_domain("ENG-0101", ws, project_root=root)
    assert "repository_summary" in repo_domain


def test_eng_0114_capability_maturity(tmp_path: Path) -> None:
    coord = get_intelligence_coordinator()
    report = coord.capability_maturity_report(layer="platform_intelligence")
    data = report.to_dict()
    assert data["schema"] == "capability_maturity/1.0"
    assert "platform_intelligence" in data["by_layer"]
    assert data["capability_count"] >= 14


def test_all_intelligence_ids_registered() -> None:
    coord = get_intelligence_coordinator()
    ids = set(coord.registered_intelligence_ids())
    for eng_id in ("ENG-0100", *_DOMAIN_IDS, "ENG-0114"):
        assert eng_id in ids, f"{eng_id} not registered"
