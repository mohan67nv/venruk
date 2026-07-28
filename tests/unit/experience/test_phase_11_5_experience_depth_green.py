"""Phase 11.5 — LayoutEngine + experience_search depth."""
from __future__ import annotations

from pathlib import Path

from venruk.experience.layout_engine import LayoutEngine
from venruk.experience.search import experience_search
from venruk.platform.tier_gate import Tier
from venruk.projections.models import WidgetDTO, WidgetType
from venruk.workspace import create_workspace


def test_layout_engine_builds_spec_and_applies_zones() -> None:
    engine = LayoutEngine()
    widget_ids = ["decision-queue", "engineering-brief", "hotspot", "risk-delta"]
    spec = engine.build_spec(
        mode_id="engineering",
        density="standard",
        tier=Tier.BUSINESS,
        intent_kind="triage",
        widget_ids=widget_ids,
    )
    assert spec.schema == "layout_spec/1.0"
    assert spec.columns >= 1
    assert spec.hero_widgets

    widgets = [WidgetDTO(type=WidgetType.SUMMARY, id=w, data={}) for w in widget_ids]
    applied = engine.apply(widgets, spec)
    assert len(applied) == len(widget_ids)
    assert all("layout_zone" in w.data for w in applied)


def test_experience_search_on_fixture_workspace(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("def handler():\n    return 'ok'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    result = experience_search("handler", workspace=ws, project_root=root, limit=10)
    assert result["schema"] == "experience_search/1.0"
    assert "results" in result
