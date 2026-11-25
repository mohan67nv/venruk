"""P-08 Wave 5 — compliance posture + policy pack + fleet vaccine stubs."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.dashboard.enterprise import install_enterprise_layer
from venruk.governance.policy_packs.loader import default_soc2_readiness_pack, load_policy_pack
from venruk.intelligence.fleet_pattern_aggregator import FleetPatternAggregator
from venruk.platform.http_middleware import install_observability_middleware


def test_policy_pack_default_schema() -> None:
    pack = default_soc2_readiness_pack()
    assert pack["schema"] == "policy-pack/1.0"
    assert pack["pack_id"] == "soc2-baseline"


def test_policy_pack_loader_validates_schema(tmp_path: Path) -> None:
    path = tmp_path / "pack.json"
    path.write_text('{"schema":"policy-pack/1.0","pack_id":"custom"}', encoding="utf-8")
    loaded = load_policy_pack(path)
    assert loaded["pack_id"] == "custom"


def test_fleet_vaccine_schema_stub(tmp_path: Path) -> None:
    agg = FleetPatternAggregator(tmp_path)
    agg.record_outcome("rule-1", "fixed")
    vaccine = agg.vaccine_schema_stub("rule-1")
    assert vaccine["schema"] == "fleet-vaccine/1.0"
    assert vaccine["anonymization_class"] == "k-anonymous-5"


def test_compliance_posture_bff_route() -> None:
    app = FastAPI()
    install_observability_middleware(app)
    install_enterprise_layer(app, project_root=Path("."))
    from venruk.dashboard.v1_routes import register_v1_routes

    register_v1_routes(app)
    client = TestClient(app)
    response = client.get(
        "/v1/api/enterprise/compliance/posture",
        headers={"X-Venruk-Tier": "enterprise"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "compliance"
    assert payload["policy_pack"]["pack_id"] == "soc2-baseline"
    assert payload["sso_security"]["all_pass"] is True
