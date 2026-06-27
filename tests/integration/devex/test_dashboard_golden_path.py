"""Dashboard golden path smoke (MRP-03 / P3-S2)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_dashboard_workspace_endpoint_returns_json(tmp_path) -> None:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("password = 'secret'\n")
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')

    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/api/workspace", params={"project_root": str(root)})
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    ws = data.get("workspace", {})
    assert ws.get("workspace_id") or ws.get("scan_id")
