"""P-02 platform shell integration smoke — routes, notifications, OIDC stub."""

from __future__ import annotations

from fastapi.testclient import TestClient

from venruk.platform.notifications import Notification, NotificationStore


def _client(tmp_path) -> tuple[TestClient, object]:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')

    from venruk.dashboard.server import app

    return TestClient(app), root


def _notification_store() -> NotificationStore:

    from venruk.dashboard.server import DEFAULT_PROJECT_ROOT

    return NotificationStore(DEFAULT_PROJECT_ROOT)


def test_notifications_api_lists_tenant_items(tmp_path) -> None:
    client, _root = _client(tmp_path)
    store = _notification_store()
    store.append(
        Notification(
            notification_id="notif-smoke-1",
            tenant_id="default",
            trigger="scan.completed",
            title="Scan complete",
            body="Workspace scan finished.",
            created_at="2026-07-15T10:00:00Z",
        )
    )

    resp = client.get(
        "/api/workspace/notifications",
        headers={"X-Venruk-Subject": "developer@local", "X-Venruk-Tenant": "default"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["count"] >= 1
    assert any(item["notification_id"] == "notif-smoke-1" for item in data["notifications"])


def test_notifications_mark_read(tmp_path) -> None:
    client, _root = _client(tmp_path)
    store = _notification_store()
    store.append(
        Notification(
            notification_id="notif-smoke-2",
            tenant_id="default",
            trigger="scan.failed",
            title="Scan failed",
            body="Retry scan.",
            created_at="2026-07-15T10:05:00Z",
        )
    )

    resp = client.patch(
        "/api/workspace/notifications/notif-smoke-2/read",
        headers={"X-Venruk-Subject": "developer@local", "X-Venruk-Tenant": "default"},
    )
    assert resp.status_code == 200
    assert resp.json()["updated"] is True


def test_sso_authorize_returns_stub_url(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_OIDC_STUB", "1")
    client, _root = _client(tmp_path)

    resp = client.get(
        "/api/v1/auth/sso/authorize",
        params={"tenant_id": "default"},
        headers={"Origin": "http://localhost:3000"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["mode"] == "stub"
    assert "/login/callback" in data["authorization_url"]


def test_sso_callback_stub_creates_session(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_OIDC_STUB", "1")
    client, _root = _client(tmp_path)

    resp = client.post(
        "/api/v1/auth/sso/callback",
        json={
            "tenant_id": "staging-org",
            "stub_subject": "user@staging.example",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["subject"] == "user@staging.example"
    assert data["tenant_id"] == "staging-org"
    assert data["id_token"]

    session_resp = client.get(
        "/api/v1/auth/sso/session",
        params={"subject": "user@staging.example"},
        headers={"X-Venruk-Subject": "user@staging.example"},
    )
    assert session_resp.status_code == 200
    assert session_resp.json()["provider"] == "oidc"


def test_sso_logout_accepts_json_body(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_OIDC_STUB", "1")
    client, _root = _client(tmp_path)

    callback = client.post(
        "/api/v1/auth/sso/callback",
        json={"tenant_id": "acme", "stub_subject": "logout@acme.com"},
    )
    assert callback.status_code == 200

    logout = client.post(
        "/api/v1/auth/sso/logout",
        json={"subject": "logout@acme.com"},
        headers={"X-Venruk-Subject": "logout@acme.com"},
    )
    assert logout.status_code == 200
    assert logout.json()["logged_out"] == "logout@acme.com"

    session = client.get(
        "/api/v1/auth/sso/session",
        params={"subject": "logout@acme.com"},
        headers={"X-Venruk-Subject": "logout@acme.com"},
    )
    assert session.status_code == 404


def test_platform_workspace_meta_smoke(tmp_path) -> None:
    client, _root = _client(tmp_path)
    resp = client.get("/api/workspace/meta", headers={"X-Venruk-Subject": "developer@local"})
    assert resp.status_code == 200
    body = resp.json()
    assert body.get("status") == "ok" or "repo_slug" in body
