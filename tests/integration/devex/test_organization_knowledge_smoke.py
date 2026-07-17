"""P-05 Wave 1 — organization workspace integration smoke (K-01, K-09)."""

from __future__ import annotations

from fastapi.testclient import TestClient

_AUTH_HEADERS = {
    "X-Venruk-Subject": "developer@local",
    "X-Venruk-Tenant": "default",
    "X-Venruk-Tier": "business",
}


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
