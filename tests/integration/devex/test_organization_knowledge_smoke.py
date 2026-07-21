"""P-05 Wave 1 — organization + knowledge integration smoke (K-01…K-09)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_AUTH_HEADERS = {
    "X-Venruk-Subject": "developer@local",
    "X-Venruk-Tenant": "default",
    "X-Venruk-Tier": "business",
}

WEB_ROOT = Path(__file__).resolve().parents[3] / "src/venruk/dashboard/web"

_WAVE1_FACE_ROUTES = (
    "/organization",
    "/organization/projects",
    "/organization/people",
    "/organization/reports",
    "/organization/projects/scans",
    "/knowledge",
)

_WAVE1_V1_ROUTES = (
    "/v1/api/workspace/view/fleet",
    "/v1/api/workspace/knowledge",
    "/v1/api/workspace/segment",
    "/v1/api/workspace/scans",
    "/v1/api/reports/export",
    "/v1/api/organization/teams",
    "/v1/api/organization/health",
    "/v1/api/organization/ownership",
)


def _dashboard_client() -> TestClient:
    from venruk.dashboard.server import app

    return TestClient(app)


def test_wave1_organization_face_routes_serve_shell() -> None:
    """K-09: static-export Face routes for org + knowledge return the workspace shell."""
    client = _dashboard_client()
    for path in _WAVE1_FACE_ROUTES:
        resp = client.get(path)
        assert resp.status_code == 200, path
        body = resp.text.lower()
        assert "venruk" in body or "workspace" in body, path


def test_wave1_v1_routes_respond_on_dashboard_app() -> None:
    """K-09: Wave 1 BFF endpoints respond (not 404) on the dashboard app."""
    client = _dashboard_client()
    for path in _WAVE1_V1_ROUTES:
        resp = client.get(path, headers=_AUTH_HEADERS)
        assert resp.status_code != 404, path


def test_wave1_organization_knowledge_bff_chain() -> None:
    """K-09: segment → portfolio → projects → knowledge → people chain returns ok payloads."""
    client = _dashboard_client()

    segment = client.get("/v1/api/workspace/segment", headers=_AUTH_HEADERS)
    assert segment.status_code == 200
    segment_payload = segment.json()
    assert segment_payload.get("status") == "ok"
    assert segment_payload.get("segment") in {"solo", "small_team", "medium", "organization"}

    fleet = client.get("/v1/api/workspace/view/fleet", headers=_AUTH_HEADERS)
    assert fleet.status_code == 200
    fleet_view = fleet.json().get("view") or {}
    assert fleet_view.get("kind") == "fleet"

    repos = client.get("/api/workspace/repos", headers=_AUTH_HEADERS)
    assert repos.status_code == 200
    repo_list = repos.json().get("repos") or []
    assert isinstance(repo_list, list)

    knowledge = client.get("/v1/api/workspace/knowledge", headers=_AUTH_HEADERS)
    assert knowledge.status_code == 200
    knowledge_payload = knowledge.json()
    assert knowledge_payload.get("status") == "ok"
    assert isinstance(knowledge_payload.get("blueprints"), list)

    teams = client.get("/v1/api/organization/teams", headers=_AUTH_HEADERS)
    assert teams.status_code == 200
    assert teams.json().get("status") == "ok"


def test_wave1_frontend_export_artifacts_present() -> None:
    """K-09: face-build output includes Wave 1 org/knowledge HTML entry points."""
    repo_root = Path(__file__).resolve().parents[3]
    frontend = repo_root / "src" / "venruk" / "dashboard" / "frontend"
    required = [
        frontend / "organization.html",
        frontend / "organization" / "projects.html",
        frontend / "organization" / "people.html",
        frontend / "organization" / "reports.html",
        frontend / "organization" / "projects" / "scans.html",
        frontend / "knowledge.html",
    ]
    for path in required:
        assert path.is_file(), path


def test_fleet_view_matches_organization_portfolio_bff() -> None:
    """M010 data_sources: GET /v1/api/workspace/view/fleet"""
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/v1/api/workspace/view/fleet", headers=_AUTH_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    view = data.get("view")
    assert isinstance(view, dict)
    assert view.get("kind") == "fleet"
    assert isinstance(view.get("widgets"), list)


def test_workspace_repos_lists_projects() -> None:
    """M014 primary data_sources: GET /api/workspace/repos"""
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/api/workspace/repos", headers=_AUTH_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert isinstance(data.get("repos"), list)


def test_fleet_summary_supports_projects_hero() -> None:
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/api/workspace/fleet/summary", headers=_AUTH_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert "repo_count" in data


def test_engineering_view_scoped_by_repo_id() -> None:
    """M015 data_sources: GET /v1/api/workspace/view/engineering with repo_id."""
    from venruk.dashboard.server import app

    client = TestClient(app)
    repos = client.get("/api/workspace/repos", headers=_AUTH_HEADERS)
    assert repos.status_code == 200
    repo_list = repos.json().get("repos") or []
    repo_id = repo_list[0]["repo_id"] if repo_list else "venruk"

    resp = client.get(
        f"/v1/api/workspace/view/engineering?repo_id={repo_id}",
        headers=_AUTH_HEADERS,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    view = data.get("view")
    assert isinstance(view, dict)
    assert isinstance(view.get("widgets"), list)


def test_organization_reports_catalog_and_schedule() -> None:
    """M013 data_sources: GET/POST /v1/api/reports/export and /v1/api/reports/schedule"""
    from venruk.dashboard.server import app

    client = TestClient(app)
    catalog = client.get("/v1/api/reports/export", headers=_AUTH_HEADERS)
    assert catalog.status_code == 200
    data = catalog.json()
    assert data.get("status") == "ok"
    reports = data.get("reports")
    assert isinstance(reports, list)
    assert len(reports) >= 1

    schedules = client.get("/v1/api/reports/schedule", headers=_AUTH_HEADERS)
    assert schedules.status_code == 200
    assert schedules.json().get("status") == "ok"

    created = client.post(
        "/v1/api/reports/schedule",
        headers={**_AUTH_HEADERS, "Content-Type": "application/json"},
        json={
            "report_id": reports[0]["id"],
            "cadence": "weekly",
            "fmt": "pdf",
            "recipients": ["team@example.com"],
        },
    )
    assert created.status_code == 200
    assert created.json().get("schedule", {}).get("report_id") == reports[0]["id"]


def test_organization_project_scans_list_and_compare() -> None:
    """M016 data_sources: GET /v1/api/workspace/scans and /v1/api/workspace/scans/compare"""
    from venruk.dashboard.server import app

    client = TestClient(app)
    repos = client.get("/api/workspace/repos", headers=_AUTH_HEADERS)
    assert repos.status_code == 200
    repo_list = repos.json().get("repos") or []
    repo_id = repo_list[0]["repo_id"] if repo_list else "venruk"
    project_root = repo_list[0].get("project_root") if repo_list else None

    params = f"repo_id={repo_id}"
    if project_root:
        params += f"&project_root={project_root}"

    listing = client.get(f"/v1/api/workspace/scans?{params}", headers=_AUTH_HEADERS)
    assert listing.status_code == 200
    payload = listing.json()
    assert payload.get("status") == "ok"
    scans = payload.get("scans")
    assert isinstance(scans, list)

    if len(scans) >= 2:
        scan_a = scans[0]["scan_id"]
        scan_b = scans[1]["scan_id"]
        compare = client.get(
            f"/v1/api/workspace/scans/compare?scan_a={scan_a}&scan_b={scan_b}&{params}",
            headers=_AUTH_HEADERS,
        )
        assert compare.status_code == 200
        data = compare.json()
        assert data.get("status") == "ok"
        assert "delta" in data


def test_knowledge_workspace_home_bff() -> None:
    """M009 data_sources: GET /v1/api/workspace/knowledge"""
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/v1/api/workspace/knowledge", headers=_AUTH_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert "passport_completeness_pct" in data
    assert isinstance(data.get("blueprints"), list)
    assert isinstance(data.get("coverage"), dict)


def test_workspace_customer_segment_bff() -> None:
    """K-08: GET /v1/api/workspace/segment drives sidebar and org sub-nav policy."""
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/v1/api/workspace/segment", headers=_AUTH_HEADERS)
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert data.get("segment") in {"solo", "small_team", "medium", "organization"}
    signals = data.get("signals")
    assert isinstance(signals, dict)
    assert "repo_count" in signals
    assert "tier" in signals


def test_organization_teams_and_ownership_bff() -> None:
    """M011 data_sources: organization teams + ownership."""
    from venruk.dashboard.server import app

    client = TestClient(app)
    teams = client.get("/v1/api/organization/teams", headers=_AUTH_HEADERS)
    assert teams.status_code == 200
    teams_data = teams.json()
    assert teams_data.get("status") == "ok"
    assert isinstance(teams_data.get("teams"), list)

    health = client.get("/v1/api/organization/health", headers=_AUTH_HEADERS)
    assert health.status_code == 200
    assert health.json().get("status") == "ok"

    ownership = client.get("/v1/api/organization/ownership", headers=_AUTH_HEADERS)
    assert ownership.status_code == 200
    payload = ownership.json()
    assert payload.get("status") == "ok"
    assert "ownership" in payload


def test_k13_finding_detail_bff_and_face_route() -> None:
    """K-13 / M019: finding detail BFF + static-export face route."""
    from venruk.app.workspace_service import build_workspace

    client = _dashboard_client()
    root = Path(__file__).resolve().parents[3]
    ws = build_workspace(root, persist=False, notify_runtime=False)
    if not ws.findings:
        pytest.skip("no findings in workspace fixture")

    first = ws.findings[0]
    finding_id = str(getattr(first, "id", None) or getattr(first, "finding_id", ""))
    assert finding_id

    detail = client.get(f"/v1/api/workspace/findings/{finding_id}", headers=_AUTH_HEADERS)
    assert detail.status_code == 200
    payload = detail.json()
    assert payload.get("status") == "ok"
    finding = payload.get("finding") or {}
    assert finding.get("title")

    face = client.get(f"/findings/detail?id={finding_id}")
    assert face.status_code == 200
    body = face.text.lower()
    assert "venruk" in body or "workspace" in body


def test_k14_blueprint_passport_bff_and_face_routes() -> None:
    """K-14 / M027, M028: blueprint + passport drill-down BFF + face routes."""
    from venruk.app.workspace_service import build_workspace
    from venruk.product.knowledge import get_knowledge_service, reset_knowledge_service

    reset_knowledge_service()
    client = _dashboard_client()
    root = Path(__file__).resolve().parents[3]
    ws = build_workspace(root, persist=False, notify_runtime=False)
    service = get_knowledge_service(project_root=root)
    blueprint = service.generate_blueprint(ws, "architecture")

    passport_resp = client.get("/v1/api/product/knowledge/passport", headers=_AUTH_HEADERS)
    assert passport_resp.status_code == 200
    passport_payload = passport_resp.json()
    assert passport_payload.get("status") == "ok"
    passport = passport_payload.get("passport") or {}
    assert passport.get("repo_id")

    blueprint_resp = client.get(
        f"/v1/api/product/knowledge/blueprints/{blueprint.blueprint_id}",
        headers=_AUTH_HEADERS,
    )
    assert blueprint_resp.status_code == 200
    blueprint_payload = blueprint_resp.json()
    assert blueprint_payload.get("status") == "ok"
    assert blueprint_payload.get("blueprint", {}).get("blueprint_id") == blueprint.blueprint_id

    passport_face = client.get("/knowledge/passport")
    assert passport_face.status_code == 200
    passport_body = passport_face.text.lower()
    assert "venruk" in passport_body or "workspace" in passport_body

    blueprint_face = client.get(f"/knowledge/blueprint/detail?id={blueprint.blueprint_id}")
    assert blueprint_face.status_code == 200
    blueprint_body = blueprint_face.text.lower()
    assert "venruk" in blueprint_body or "workspace" in blueprint_body


def test_k15_executive_trends_benchmarks_bff_and_face_routes() -> None:
    """K-15 / M005–M006, M018, M029: executive, trends, benchmarks BFF + face shells."""
    client = _dashboard_client()

    for kind in ("executive", "trends", "benchmarks"):
        resp = client.get(f"/v1/api/workspace/view/{kind}", headers=_AUTH_HEADERS)
        assert resp.status_code == 200, kind
        payload = resp.json()
        assert payload.get("status") == "ok", kind
        view = payload.get("view") or {}
        assert isinstance(view.get("widgets"), list), kind

    for path in (
        "/engineering?mode=executive&profile=executive",
        "/engineering?mode=trends",
        "/engineering?mode=benchmarks",
    ):
        face = client.get(path)
        assert face.status_code == 200, path
        body = face.text.lower()
        assert "venruk" in body or "workspace" in body, path


def test_k16_command_palette_polish_wired() -> None:
    """K-16 / M024: grouped palette builder + polished overlay markup."""
    builder = (WEB_ROOT / "src/lib/build-command-palette-actions.ts").read_text(encoding="utf-8")
    palette = (WEB_ROOT / "src/components/CommandPalette.tsx").read_text(encoding="utf-8")
    shortcuts = (WEB_ROOT / "src/lib/keyboard-shortcuts.ts").read_text(encoding="utf-8")

    assert "buildCommandPaletteActions" in builder
    assert 'group: "navigation"' in builder
    assert "/onboarding" in builder
    assert "/notifications" in builder
    assert "/knowledge" in builder
    assert "workspace-palette-group-label" in palette
    assert "workspace-palette-footer" in palette
    assert "COMMAND_PALETTE_GROUP_LABELS" in palette
    assert "CommandPaletteGroup" in shortcuts
