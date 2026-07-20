"""P-04 execution workspace integration smoke."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _client(tmp_path) -> TestClient:
    root = tmp_path / "proj"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')

    from venruk.dashboard.server import app

    return TestClient(app)


def test_remediation_queue_requires_business_tier(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.get(
        "/v1/api/remediation/queue",
        headers={"X-Venruk-Tier": "community"},
    )
    assert resp.status_code in {403, 404}


def test_remediation_queue_returns_ok_for_business_tier(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.get(
        "/v1/api/remediation/queue",
        headers={"X-Venruk-Subject": "developer@local", "X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data.get("status") == "ok"
    assert isinstance(data.get("queue"), list)


def test_execution_session_routes_registered(tmp_path) -> None:
    _client(tmp_path)
    from venruk.dashboard.server import app

    paths = [getattr(route, "path", None) for route in app.routes]
    assert "/v1/api/product/execution/sessions" in paths


def test_face_execution_route_serves_clean_url() -> None:
    from venruk.dashboard.server import app

    client = TestClient(app)
    resp = client.get("/execution")
    assert resp.status_code == 200
    assert "Venruk" in resp.text or "workspace" in resp.text.lower()


def test_remediation_validate_route(tmp_path) -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from venruk.dashboard.v1_routes import register_v1_routes
    from venruk.fixes.autonomous import RemediationRecord, RemediationStore

    root = tmp_path / "proj"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "proj"\nversion = "0.1.0"\n')

    store = RemediationStore(root)
    store.save(
        RemediationRecord(
            remediation_id="rem-val",
            finding_id="f1",
            state="awaiting_approval",
            attempts=1,
            fix_code="# fix",
            explanation="test",
            evidence_refs=["f1"],
            confidence="medium",
            requires_human_review=True,
            approved_by="",
            rejected_by="",
            reject_reason="",
            pr_url="",
            created_at="t",
            updated_at="t",
            transitions=[{"state": "awaiting_approval", "at": "t"}],
        )
    )

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app)
    resp = client.post(
        "/v1/api/remediation/rem-val/validate",
        headers={"X-Venruk-Subject": "developer@local", "X-Venruk-Tier": "business"},
    )
    assert resp.status_code in {200, 400}
    if resp.status_code == 200:
        data = resp.json()
        assert data.get("status") == "ok"
        assert data.get("validation") is not None


def test_fix_generate_bff_route(tmp_path) -> None:
    client = _client(tmp_path)
    resp = client.post(
        "/v1/api/product/fix/generate",
        json={"finding_id": "missing-finding"},
        headers={"X-Venruk-Tier": "business"},
    )
    assert resp.status_code == 404
