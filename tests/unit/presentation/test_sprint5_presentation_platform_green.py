"""Sprint 5 — Presentation Platform (ENG-0400…0414, UI wire)."""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import get_platform_core_coordinator, reset_platform_core_coordinator
from venruk.experience.coordinator import reset_experience_coordinator
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.presentation.coordinator import get_presentation_coordinator, reset_presentation_coordinator
from venruk.projections.models import ViewKind
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace

REPO_ROOT = Path(__file__).resolve().parents[3]
WEB_ROOT = REPO_ROOT / "src/venruk/dashboard/web"


@pytest.fixture(autouse=True)
def _reset_singletons() -> None:
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()
    reset_presentation_coordinator()
    yield
    reset_eng_capability_registry()
    reset_platform_core_coordinator()
    reset_intelligence_coordinator()
    reset_reasoning_coordinator()
    reset_experience_coordinator()
    reset_presentation_coordinator()


def test_eng_0400_presentation_coordinator_renders_view(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("eval(user_input)\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    coord = get_presentation_coordinator(project_root=root)
    result = coord.render_view(
        ws,
        ViewKind.ENGINEERING,
        tenant=TenantConfig(tier=Tier.BUSINESS),
        use_cache=False,
    )
    assert result.view.get("kind") == "engineering"
    assert result.view.get("widgets")
    assert result.composition_strategy in {"adaptive", "static"}
    assert result.version == "presentation-result/1.0"


def test_eng_0400_adaptive_layout_zones_on_business_tier(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "main.py").write_text("password = 'secret'\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)

    result = get_presentation_coordinator(project_root=root).render_view(
        ws,
        ViewKind.ENGINEERING,
        tenant=TenantConfig(tier=Tier.BUSINESS),
        use_cache=False,
    )
    if result.composition_strategy == "adaptive":
        assert result.layout is not None
        widgets = result.view.get("widgets", [])
        assert any(w.get("layout_zone") for w in widgets)


def test_platform_core_present_delegates(tmp_path: Path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    ws = create_workspace(root, persist=False, notify_runtime=False)
    core = get_platform_core_coordinator()
    result = core.present(ws, "engineering", project_root=root, tenant=TenantConfig(tier=Tier.COMMUNITY))
    assert result.version == "presentation-result/1.0"
    assert result.view.get("widgets")


def test_v1_workspace_view_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    client = TestClient(app, raise_server_exceptions=False)

    r = client.get(
        "/v1/api/workspace/view/engineering",
        headers={"X-Venruk-Tier": "business", "X-Venruk-Density": "standard"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["view"]["kind"] == "engineering"
    assert body["composition_strategy"] in {"adaptive", "static"}


def test_v1_pdf_export_route(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    r = client.get(
        "/v1/api/workspace/report/export",
        params={"profile": "developer", "fmt": "pdf"},
        headers={"X-Venruk-Tier": "team"},
    )
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/pdf")
    assert r.content.startswith(b"%PDF")


def test_frontend_v1_view_routes_wired() -> None:
    bff = (WEB_ROOT / "src/lib/bff-fetch.ts").read_text(encoding="utf-8")
    routes = (WEB_ROOT / "src/lib/view-routes.ts").read_text(encoding="utf-8")
    assert "/v1/api/workspace/view/engineering" in bff
    assert "/v1/api/workspace/view/" in routes
    assert '"/api/workspace/view/' not in routes


def test_frontend_sse_hook_exists() -> None:
    hook = (WEB_ROOT / "src/lib/hooks/useWorkspaceSse.ts").read_text(encoding="utf-8")
    shell = (WEB_ROOT / "src/components/WorkspaceShell.tsx").read_text(encoding="utf-8")
    assert "/v1/api/workspace/events/patches" in hook
    assert "useWorkspaceSse" in shell


def test_frontend_decision_action_client_wired() -> None:
    widget = (WEB_ROOT / "src/components/widgets/batch-a/DecisionQueueWidget.tsx").read_text(
        encoding="utf-8"
    )
    v1 = (WEB_ROOT / "src/lib/v1-api.ts").read_text(encoding="utf-8")
    assert "postDecisionAction" in v1
    assert "postDecisionAction" in widget
    assert "/v1/api/workspace/decisions/" in v1


def test_command_palette_experience_search_wired() -> None:
    palette = (WEB_ROOT / "src/components/CommandPalette.tsx").read_text(encoding="utf-8")
    assert "fetchExperienceSearch" in palette
    assert "/v1/api/workspace/search" in (WEB_ROOT / "src/lib/v1-api.ts").read_text(encoding="utf-8")
