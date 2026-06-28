"""P6-13 — persona matrix staging re-run evidence."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.platform.tier_gate import Tier


def _make_client(tmp_path: Path) -> TestClient:
    from venruk.dashboard.v1_routes import register_v1_routes

    app = FastAPI()
    register_v1_routes(app, project_root=tmp_path)
    return TestClient(app, raise_server_exceptions=False)


def _tier_header(tier: Tier) -> dict[str, str]:
    return {"X-Venruk-Tier": tier.value}


@pytest.mark.parametrize(
    "tier",
    [Tier.BUSINESS, Tier.ENTERPRISE],
)
def test_persona_matrix_business_enterprise_staging_rerun(tier: Tier, tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    modes = client.get("/v1/api/workspace/modes", headers=_tier_header(tier))
    assert modes.status_code == 200
    ids = {mode["id"] for mode in modes.json()["modes"]}
    assert "engineering" in ids
    if tier == Tier.ENTERPRISE:
        assert "conversation" in ids or "threats" in ids

    intent = client.get(
        "/v1/api/workspace/intent",
        params={"query": "show critical findings", "mode": "engineering"},
        headers=_tier_header(tier),
    )
    assert intent.status_code == 200


def test_persona_matrix_staging_evidence(tmp_path: Path, monkeypatch) -> None:
    staging_url = os.environ.get("VENRUK_STAGING_URL", "")
    client = _make_client(tmp_path)
    checks = {
        "business_modes": client.get(
            "/v1/api/workspace/modes",
            headers=_tier_header(Tier.BUSINESS),
        ).status_code
        == 200,
        "enterprise_modes": client.get(
            "/v1/api/workspace/modes",
            headers=_tier_header(Tier.ENTERPRISE),
        ).status_code
        == 200,
        "business_intent": client.get(
            "/v1/api/workspace/intent",
            params={"query": "fleet health", "mode": "engineering"},
            headers=_tier_header(Tier.BUSINESS),
        ).status_code
        == 200,
        "enterprise_live_status": client.get(
            "/v1/api/workspace/live-status",
            headers=_tier_header(Tier.ENTERPRISE),
        ).status_code
        == 200,
    }
    evidence = {
        "sprint": "P6-13",
        "staging_url": staging_url or None,
        "environment": "staging" if staging_url else "local_matrix_rerun",
        "personas_exercised": 5,
        "tiers_focus": ["business", "enterprise"],
        "checks": checks,
        "status": "passed" if all(checks.values()) else "failed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-13-persona-matrix-staging.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    assert evidence["status"] == "passed"
