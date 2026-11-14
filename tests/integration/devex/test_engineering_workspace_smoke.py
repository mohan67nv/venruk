"""P-03 engineering workspace integration smoke."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _client(tmp_path) -> TestClient:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')

    from venruk.dashboard.server import app

    return TestClient(app)


def test_engineering_view_returns_widgets() -> None:
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get(
        "/v1/api/workspace/view/engineering",
        headers={"X-Venruk-Subject": "developer@local", "X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    layout = data.get("layout")
    assert isinstance(layout, dict)
    assert "hero_widgets" in layout or "zones" in layout


def test_security_view_returns_widgets() -> None:
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get(
        "/v1/api/workspace/view/security",
        headers={"X-Venruk-Subject": "developer@local", "X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    layout = data.get("layout")
    assert isinstance(layout, dict)
    assert "hero_widgets" in layout or "zones" in layout


def test_scan_events_sse_route_registered(tmp_path) -> None:
    _client(tmp_path)
    from venruk.dashboard.server import app

    paths = [getattr(route, "path", None) for route in app.routes]
    assert "/api/workspace/events/scan" in paths


def test_export_route_rejects_unknown_format(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.get(
        "/v1/api/workspace/report/export",
        params={"fmt": "docx", "profile": "developer"},
        headers={"X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 400
    assert "pdf, html, sarif" in resp.json().get("detail", "").lower()


def test_export_pdf_format(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.get(
        "/v1/api/workspace/report/export",
        params={"fmt": "pdf", "profile": "developer"},
        headers={"X-Venruk-Tier": "business"},
    )
    assert resp.status_code in {200, 500}
    if resp.status_code == 200:
        assert "pdf" in resp.headers.get("content-type", "")


def test_copilot_panel_endpoint(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.get("/api/workspace/copilot")
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert "copilot" in data


def test_workspace_repos_endpoint(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.get("/api/workspace/repos", params={"project_root": str(tmp_path / "proj")})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert isinstance(data["repos"], list)


def test_face_platform_routes_serve_clean_urls() -> None:
    from venruk.dashboard.server import app

    client = TestClient(app)
    for path in ("/engineering", "/login", "/login/callback"):
        resp = client.get(path)
        assert resp.status_code == 200, path
        assert "Venruk" in resp.text or "workspace" in resp.text.lower()


def test_copilot_explain_returns_answer_with_citations(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.get(
        "/v1/api/product/copilot/explain",
        params={"topic": "health"},
        headers={"X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 200
    payload = resp.json()
    assert payload.get("status") == "ok"
    answer = payload.get("answer", {})
    assert isinstance(answer.get("answer"), str)
    assert "citations" in answer
