"""Sprint 9 Phases 9.5 + 9.6 — PC-05 Enterprise + DDE delight runtime/engines + CLI."""
from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from venruk.app.core_coordinator import reset_platform_core_coordinator
from venruk.enterprise.coordinator import reset_enterprise_coordinator
from venruk.fleet.materialized_store import MaterializedFleetStore, MaterializedRepoSummary
from venruk.intelligence.coordinator import reset_intelligence_coordinator
from venruk.platform.eng_capability_registry import reset_eng_capability_registry
from venruk.platform.tier_gate import TenantConfig, Tier
from venruk.product.delight import (
    DelightPolicy,
    GuardrailRejection,
    get_delight_runtime,
    reset_delight_runtime,
)
from venruk.product.enterprise import get_enterprise_product_service, reset_enterprise_product_service
from venruk.product.registry import get_product_registry, reset_product_registry
from venruk.reasoning.coordinator import reset_reasoning_coordinator
from venruk.workspace import create_workspace


@pytest.fixture(autouse=True)
def _reset() -> None:
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_enterprise_coordinator, reset_enterprise_product_service,
        reset_product_registry, reset_delight_runtime,
    ):
        r()
    yield
    for r in (
        reset_eng_capability_registry, reset_platform_core_coordinator,
        reset_intelligence_coordinator, reset_reasoning_coordinator,
        reset_enterprise_coordinator, reset_enterprise_product_service,
        reset_product_registry, reset_delight_runtime,
    ):
        r()


def _workspace(tmp_path: Path):
    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("password = 'x'\n")
    return create_workspace(root, persist=False, notify_runtime=False), root


def _seed_portfolio(root: Path, org_id: str = "org-1") -> None:
    store = MaterializedFleetStore(root)
    now = datetime.now(UTC).isoformat()
    store.upsert_repo(
        MaterializedRepoSummary(
            org_id=org_id, repo_id="repo-a", computed_at=now, status="current",
            error=None, staleness_policy="default", health_score=88.0,
            critical_count=1, trend_7d=0.1, last_scan_id="scan-a",
        )
    )


# ── Phase 9.5 — PC-05 Enterprise ────────────────────────────────────────────

def test_pc05_registered_partial() -> None:
    rec = get_product_registry().get("PC-05")
    assert rec.status == "partial"
    assert rec.package == "venruk.product.enterprise"


def test_pc05_scorecard_from_portfolio(tmp_path: Path) -> None:
    _, root = _workspace(tmp_path)
    _seed_portfolio(root, org_id="acme")
    svc = get_enterprise_product_service(project_root=root)
    scorecard = svc.scorecard("acme", TenantConfig(tenant_id="acme", tier=Tier.BUSINESS))
    assert scorecard.org_id == "acme"
    assert scorecard.repo_count == 1
    assert scorecard.license_entitled is True
    assert scorecard.version == "product-enterprise-scorecard/1.0"


def test_pc05_health_delegates_to_coordinator(tmp_path: Path) -> None:
    _, root = _workspace(tmp_path)
    _seed_portfolio(root)
    health = get_enterprise_product_service(project_root=root).health(TenantConfig(tier=Tier.TEAM))
    assert health["schema"] == "enterprise_health/1.0"


# ── Phase 9.6 — DDE delight ─────────────────────────────────────────────────

def test_dde_registered_partial() -> None:
    rec = get_product_registry().get("DDE")
    assert rec.status == "partial"


def test_dde_roast_grounded_and_targets_repository(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    exp = get_delight_runtime(project_root=root).generate(ws, "roast")
    assert exp["kind"] == "roast"
    assert exp["evidence"]
    assert exp["text"]


def test_dde_wrapped_and_compliment(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    runtime = get_delight_runtime(project_root=root)
    assert runtime.generate(ws, "wrapped")["kind"] == "wrapped"
    assert runtime.generate(ws, "compliment")["kind"] == "compliment"


def test_dde_achievement_from_identity(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    exp = get_delight_runtime(project_root=root).generate(ws, "achievement")
    assert exp["kind"] == "achievement"
    assert "achievements" in exp


def test_dde_roast_blocked_by_enterprise_policy(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    runtime = get_delight_runtime(project_root=root)
    policy = DelightPolicy(humor_allowed=False)
    with pytest.raises(GuardrailRejection):
        runtime.generate(ws, "roast", policy=policy)


def test_dde_disabled_experience_blocked(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    runtime = get_delight_runtime(project_root=root)
    policy = DelightPolicy(disabled_experiences=frozenset({"wrapped"}))
    with pytest.raises(GuardrailRejection):
        runtime.generate(ws, "wrapped", policy=policy)


def test_dde_unknown_experience_raises(tmp_path: Path) -> None:
    ws, root = _workspace(tmp_path)
    with pytest.raises(ValueError):
        get_delight_runtime(project_root=root).generate(ws, "does-not-exist")


# ── v1 routes ────────────────────────────────────────────────────────────────

def test_v1_enterprise_and_delight_routes(tmp_path: Path) -> None:
    from venruk.dashboard.v1_routes import register_v1_routes

    root = tmp_path / "proj"
    root.mkdir()
    (root / "app.py").write_text("x = 1\n")
    _seed_portfolio(root, org_id="org-1")

    app = FastAPI()
    register_v1_routes(app, project_root=root)
    client = TestClient(app, raise_server_exceptions=False)

    health = client.get("/v1/api/product/enterprise/health", headers={"X-Venruk-Tier": "team"})
    assert health.status_code == 200

    scorecard = client.get("/v1/api/product/enterprise/scorecard/org-1", headers={"X-Venruk-Tier": "business"})
    assert scorecard.status_code == 200
    assert scorecard.json()["scorecard"]["org_id"] == "org-1"

    exp = client.post("/v1/api/product/delight/experience", json={"kind": "wrapped"})
    assert exp.status_code == 200
    assert exp.json()["status"] == "ok"

    roast_blocked = client.post(
        "/v1/api/product/delight/experience",
        json={"kind": "roast", "policy": {"humor_allowed": False}},
    )
    assert roast_blocked.json()["status"] == "rejected"


def test_product_cli_registered() -> None:
    from venruk.cli.app import app as cli_app

    names = {getattr(g, "name", None) for g in cli_app.registered_groups}
    assert "product" in names
