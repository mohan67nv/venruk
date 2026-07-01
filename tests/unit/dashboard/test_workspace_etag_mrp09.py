"""MRP-09 / IF IS7 — workspace export ETag."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def workspace_client():
    with patch("venruk.dashboard.server.init_db"), \
         patch("venruk.dashboard.server.sync_store_to_db"), \
         patch("venruk.dashboard.models.db.init_db"), \
         patch.dict("os.environ", {"VENRUK_AUTH_MODE": "solo"}, clear=False):
        from venruk.dashboard.server import app
        from venruk.dashboard.models.db import get_db

        app.dependency_overrides[get_db] = lambda: MagicMock()
        app.router.lifespan_context = None
        yield TestClient(app, raise_server_exceptions=False)
        app.dependency_overrides.clear()


def _hdr() -> dict[str, str]:
    return {"X-Venruk-User": "u1", "X-Venruk-Roles": "viewer"}


@patch("venruk.dashboard.server.FaceService")
def test_workspace_export_etag_and_304(mock_face, workspace_client: TestClient) -> None:
    ws = MagicMock()
    ws.to_dict.return_value = {"workspace_id": "ws-1", "findings": []}
    snap = MagicMock(snapshot_id="snap-1")
    mock_face.return_value.build.return_value = MagicMock(workspace=ws, snapshot=snap)

    first = workspace_client.get("/api/workspace", headers=_hdr())
    assert first.status_code == 200
    etag = first.headers.get("ETag", "").strip('"')
    assert etag

    second = workspace_client.get(
        "/api/workspace",
        headers={**_hdr(), "If-None-Match": etag},
    )
    assert second.status_code == 304
