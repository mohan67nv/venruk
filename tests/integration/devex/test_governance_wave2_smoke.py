"""P-06 Wave 2 — governance BFF + settings face smoke (H-05…H-08)."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_BUSINESS_HEADERS = {
    "X-Venruk-Subject": "owner@org-a",
    "X-Venruk-Tenant": "org-a",
    "X-Venruk-Tier": "business",
}

_TEAM_HEADERS = {
    "X-Venruk-Subject": "owner@org-a",
    "X-Venruk-Tenant": "org-a",
    "X-Venruk-Tier": "team",
}

_WAVE2_FACE_ROUTES = (
    "/settings/policies",
    "/settings/suppressions",
)

_WAVE2_V1_ROUTES = (
    "/v1/api/governance/policies",
    "/v1/api/governance/suppressions",
)


def _dashboard_client() -> TestClient:
    from venruk.dashboard.server import app

    return TestClient(app)


def test_wave2_settings_face_routes_serve_shell() -> None:
    client = _dashboard_client()
    for path in _WAVE2_FACE_ROUTES:
        resp = client.get(path)
        assert resp.status_code == 200, path
        body = resp.text.lower()
        assert "venruk" in body or "workspace" in body, path


def test_wave2_governance_routes_respond() -> None:
    client = _dashboard_client()
    policies = client.get("/v1/api/governance/policies", headers=_BUSINESS_HEADERS)
    assert policies.status_code == 200
    payload = policies.json()
    assert payload.get("status") == "ok"
    assert isinstance(payload.get("policies"), list)

    suppressions = client.get("/v1/api/governance/suppressions", headers=_TEAM_HEADERS)
    assert suppressions.status_code == 200
    assert suppressions.json().get("status") == "ok"


def test_wave2_suppression_crud_chain(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    client = _dashboard_client()
    create = client.post(
        "/v1/api/governance/suppressions",
        headers=_TEAM_HEADERS,
        json={
            "rule_id": "CC-SEC-001",
            "reason": "Legacy module accepted risk",
            "repo_id": "repo-1",
        },
    )
    assert create.status_code == 200
    created = create.json().get("suppression") or {}
    suppression_id = created.get("suppression_id")
    assert suppression_id

    listed = client.get("/v1/api/governance/suppressions?repo_id=repo-1", headers=_TEAM_HEADERS)
    assert listed.status_code == 200
    listed_payload = listed.json().get("suppressions", [])
    assert any(item.get("suppression_id") == suppression_id for item in listed_payload)

    deleted = client.delete(
        f"/v1/api/governance/suppressions/{suppression_id}",
        headers=_TEAM_HEADERS,
    )
    assert deleted.status_code == 200
    assert deleted.json()["suppression"]["active"] is False


def test_wave2_policy_evaluate_endpoint() -> None:
    client = _dashboard_client()
    response = client.post(
        "/v1/api/governance/policies/test",
        headers=_BUSINESS_HEADERS,
        json={
            "repo_id": "repo-1",
            "scan": {
                "findings": [{"id": "f1", "severity": "critical"}],
                "metadata": {"attack_paths": {"finding_meta": {"f1": {"reachable": True}}}},
            },
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload.get("status") == "ok"
    assert payload.get("verdict") in {"allow", "warn", "block"}
    assert isinstance(payload.get("evaluations"), list)
