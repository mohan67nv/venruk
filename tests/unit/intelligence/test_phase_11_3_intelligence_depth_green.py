"""Phase 11.3 — all INTELLIGENCE_DOMAINS derivers on fixture workspace."""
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


def test_intelligence_domains_count() -> None:
    assert len(_DOMAIN_IDS) == 13


@pytest.mark.parametrize("eng_id", _DOMAIN_IDS)
def test_domain_deriver_on_fixture_workspace(eng_id: str, tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    coord = get_intelligence_coordinator()
    result = coord.derive_domain(eng_id, ws, project_root=root, trend_series={})
    assert isinstance(result, dict)
    assert result
