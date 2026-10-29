"""P-03 Wave 2 — scan enqueues and engineering view returns layout."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_workspace_repos_lists_active_repo(tmp_path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')

    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/api/workspace/repos", params={"project_root": str(root)})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert isinstance(data["repos"], list)
    assert data.get("active_repo_id")


def test_engineering_scan_populates_view_layout() -> None:
    """Scan enqueue + engineering view layout on the default workspace (stable store)."""
    from venruk.dashboard.server import app

    client = TestClient(app)
    headers = {"X-Venruk-Subject": "developer@local", "X-Venruk-Tier": "business"}

    scan = client.post(
        "/api/workspace/scan",
        json={"scan_mode": "quick"},
        headers={**headers, "X-Venruk-Roles": "admin"},
    )
    assert scan.status_code == 200
    assert scan.json().get("status") == "ok"

    view = client.get(
        "/v1/api/workspace/view/engineering",
        headers=headers,
    )
    assert view.status_code == 200
    payload = view.json()
    assert payload.get("status") == "ok"
    layout = payload.get("layout")
    view_body = payload.get("view", {})
    has_layout = isinstance(layout, dict) and ("hero_widgets" in layout or "zones" in layout)
    has_widgets = isinstance(view_body, dict) and len(view_body.get("widgets", [])) > 0
    assert has_layout or has_widgets
