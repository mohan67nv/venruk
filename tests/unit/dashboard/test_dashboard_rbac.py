"""dashboard server — auth + RBAC denial unit tests (R-A-V1-2, IF-CR-3)."""
from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Test client with mocked DB, filesystem, and enterprise layer."""
    with patch("venruk.dashboard.server.init_db"), \
         patch("venruk.dashboard.server.sync_store_to_db"), \
         patch("venruk.dashboard.models.db.init_db"), \
         patch.dict("os.environ", {"VENRUK_AUTH_MODE": "solo"}, clear=False):
        from venruk.dashboard.server import app
        from venruk.dashboard.models.db import get_db  # real dependency function

        # Override the DB dependency so TestClient never touches SQLAlchemy
        mock_session = MagicMock()
        app.dependency_overrides[get_db] = lambda: mock_session

        app.router.lifespan_context = None
        return TestClient(app)


def _hdr(roles: str = "viewer") -> dict[str, str]:
    return {
        "X-Venruk-User": "user-1",
        "X-Venruk-Tenant": "t1",
        "X-Venruk-Roles": roles,
    }


# ── Read endpoints ──────────────────────────────────────────

def test_get_findings_viewer_allowed(client) -> None:
    resp = client.get("/api/findings", headers=_hdr("viewer"))
    assert resp.status_code == 200


def test_get_findings_anon_denied(client) -> None:
    """Empty roles means no scopes granted — expect 403 Forbidden."""
    resp = client.get("/api/findings", headers=_hdr(""))
    assert resp.status_code == 403


@patch("venruk.dashboard.server.FaceService")
def test_get_workspace_viewer_allowed(mock_face, client) -> None:
    mock_bundle = MagicMock()
    mock_bundle.workspace.to_dict.return_value = {"repo_id": "test-repo", "status": "ok"}
    mock_bundle.snapshot.snapshot_id = "snap-test"
    mock_face.return_value.build.return_value = mock_bundle
    resp = client.get("/api/workspace", headers=_hdr("viewer"))
    assert resp.status_code == 200


# ── Write endpoint ──────────────────────────────────────────

def test_sync_store_viewer_forbidden(client) -> None:
    resp = client.get("/api/sync-store", headers=_hdr("viewer"))
    assert resp.status_code == 403


def test_sync_store_developer_allowed(client) -> None:
    resp = client.get("/api/sync-store", headers=_hdr("developer"))
    assert resp.status_code == 200


# ── Admin ───────────────────────────────────────────────────

def test_admin_sync_allowed(client) -> None:
    resp = client.get("/api/sync-store", headers=_hdr("admin"))
    assert resp.status_code == 200