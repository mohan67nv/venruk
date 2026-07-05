"""Sprint 4 — Engineering Experience (ENG-0300…0310)."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.experience.coordinator import get_experience_coordinator, reset_experience_coordinator
from venruk.experience.decision_actions import DecisionActionService
from venruk.experience.layout_engine import LayoutEngine
from venruk.experience.navigation import build_deep_link, build_navigation_model
from venruk.experience.search import experience_search
from venruk.experience.workspace_memory import WorkspaceSessionMemory
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()


def test_eng_0300_coordinator_compose_produces_layout_and_widgets(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    coord = get_experience_coordinator(project_root=root)
    result = coord.compose(ws, mode_id="engineering", query="fix critical issues", tenant=TenantConfig(tier=Tier.BUSINESS))
    assert result.composition_strategy == "adaptive"
    assert result.layout.hero_widgets
    assert len(result.widget_ids) >= 1
    assert result.reasoning_trace_id.startswith("rtrace-")
    assert len(result.decision_queue) >= 0


def test_eng_0306_layout_engine_zones(tmp_path: Path) -> None:
    engine = LayoutEngine()
    spec = engine.build_spec(
        mode_id="engineering",
        density="standard",
        tier=Tier.BUSINESS,
        intent_kind="triage",
        widget_ids=["decision-queue", "engineering-brief", "hotspot", "benchmark"],
    )
    assert spec.columns == 2
    assert "decision-queue" in spec.hero_widgets

    from venruk.projections.models import WidgetDTO, WidgetType

    widgets = [
        WidgetDTO(type=WidgetType.SUMMARY, id=w, data={})
        for w in ["engineering-brief", "decision-queue", "hotspot"]
    ]
    applied = engine.apply(widgets, spec)
    assert applied[0].id == "decision-queue"
    assert applied[0].data.get("layout_zone") == "hero"


def test_eng_0308_workspace_session_persists(tmp_path: Path) -> None:
    mem = WorkspaceSessionMemory(tmp_path)
    s1 = mem.save(workspace_id="ws-1", actor="alice", mode="security", intent_kind="investigate", query="sqli")
    s2 = mem.load(workspace_id="ws-1", actor="alice")
    assert s2 is not None
    assert s2.last_mode == "security"
    assert s2.session_id == s1.session_id


def test_eng_0309_navigation_and_deep_link() -> None:
    nav = build_navigation_model(TenantConfig(tier=Tier.TEAM))
    assert any(m["id"] == "threats" for m in nav.modes)
    link = build_deep_link(mode="security", finding_id="f-001", widget_id="decision-queue")
    assert "mode=security" in link
    assert "finding_id=f-001" in link


def test_eng_0310_experience_search(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "main.py").write_text("password = 'x'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    result = experience_search("password", workspace=ws, limit=10)
    assert result["schema"] == "experience_search/1.0"
    assert "results" in result


def test_platform_core_compose_experience_delegates(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    core = get_platform_core_coordinator()
    result = core.compose_experience(ws, mode_id="engineering", project_root=root)
    assert result.version == "experience-result/1.0"


def test_decision_action_api_records_memory(tmp_path: Path) -> None:
    svc = DecisionActionService(tmp_path)
    result = svc.execute(
        "defer",
        decision_id="dec.test",
        finding_id="f-1",
        finding_fingerprint="fp-abc",
        finding_category="sqli",
        actor="tester",
    )
    assert result.backend_recorded is True
    assert result.requires_human_review is True


def test_v1_compose_and_search_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    r = client.get("/v1/api/workspace/compose", headers={"X-Venruk-Tier": "business"})
    assert r.status_code == 200
    body = r.json()
    assert body["composition_strategy"] in {"adaptive", "static"}
    assert "layout" in body

    r2 = client.get("/v1/api/workspace/search", params={"q": "test"}, headers={"X-Venruk-Tier": "team"})
    assert r2.status_code == 200
    assert r2.json()["schema"] == "experience_search/1.0"
