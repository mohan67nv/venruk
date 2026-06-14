"""FND1 — workspace view cache-hit telemetry."""
from __future__ import annotations

import pytest

from venruk.app.face_service import FaceService
from venruk.intelligence.services import derive_intelligence
from venruk.projections.builder import Density
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.models import ViewKind
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _clean_cache() -> None:
    reset_read_model_cache()
    yield
    reset_read_model_cache()


@pytest.fixture
def small_repo(tmp_path):
    root = tmp_path / "small"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "small"\nversion = "0.1.0"\n')
    return root


def test_render_view_with_cache_status_miss_then_hit(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    service = FaceService()

    view_cold, cache_hit_cold = service.render_view_with_cache_status(
        ws,
        ViewKind.ENGINEERING,
        intelligence=intel,
        density=Density.STANDARD,
    )
    view_warm, cache_hit_warm = service.render_view_with_cache_status(
        ws,
        ViewKind.ENGINEERING,
        intelligence=intel,
        density=Density.STANDARD,
    )

    assert cache_hit_cold is False
    assert cache_hit_warm is True
    assert view_cold == view_warm
