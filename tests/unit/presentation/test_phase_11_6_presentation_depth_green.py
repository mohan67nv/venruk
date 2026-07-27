"""Phase 11.6 — PDF export route + OpenAPI spec artifact."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

_REPO_ROOT = Path(__file__).resolve().parents[3]
_OPENAPI_PATH = _REPO_ROOT / "docs" / "api" / "openapi_v1.json"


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


def test_openapi_v1_json_exists_and_documents_workspace_view() -> None:
    assert _OPENAPI_PATH.is_file(), f"missing {_OPENAPI_PATH}"
    spec = json.loads(_OPENAPI_PATH.read_text(encoding="utf-8"))
    assert spec.get("openapi", "").startswith("3.")
    path_key = "/v1/api/workspace/view/{kind}"
    assert path_key in spec.get("paths", {})
    get_op = spec["paths"][path_key]["get"]
    assert "kind" in get_op.get("parameters", [{}])[0].get("name", "") or any(
        p.get("name") == "kind" for p in get_op.get("parameters", [])
    )
