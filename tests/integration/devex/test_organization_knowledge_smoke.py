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
