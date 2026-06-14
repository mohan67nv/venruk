"""EngineeringProjection — Face S3 green path."""
from __future__ import annotations

import pytest

from venruk.projections.builder import ProjectionBuilder
from venruk.projections.cache import reset_read_model_cache
from venruk.projections.engineering_projection import (
    EngineeringProjection,
    PlatformIntelligenceDomains,
    build_engineering_projection,
)
from venruk.projections.models import ViewKind
from venruk.intelligence.services import derive_intelligence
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


def test_build_engineering_projection_groups_intelligence(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    projection = build_engineering_projection(ws, intel)

    assert isinstance(projection, EngineeringProjection)
    assert projection.repo_id
    assert projection.snapshot_id
    assert isinstance(projection.intelligence, PlatformIntelligenceDomains)
    assert "engineering" in projection.intelligence.to_dict()
    assert "risk" in projection.intelligence.to_dict()
    assert projection.summary["finding_count"] >= 0
    assert "decisions" in projection.to_dict()


def test_projection_builder_emits_engineering_projection(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)
    builder = ProjectionBuilder()

    projection = builder.build_projection(ws, intel)
    view = builder.build(ws, intel, ViewKind.ENGINEERING)

    assert projection.to_dict()["repo_id"] == ws.repo_id
    assert len(view.widgets) == 11
    assert view.widgets[0].id == "engineering-brief"


def test_engineering_projection_is_deterministic(small_repo) -> None:
    ws = create_workspace(small_repo, persist=False, notify_runtime=False)
    intel = derive_intelligence(ws)

    first = build_engineering_projection(ws, intel).to_dict()
    second = build_engineering_projection(ws, intel).to_dict()
    assert first == second
