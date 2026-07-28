"""Phase 11.7 — config, api_gateway, background modules + tenant feature flag override."""
from __future__ import annotations

import pytest

from venruk.engineering_os.api_gateway import APIGatewayRuntime, APIRequest
from venruk.engineering_os.background import BackgroundServiceManager
from venruk.engineering_os.config import SystemConfigManager
from venruk.engineering_os.coordinator import reset_engineering_os_coordinator
from venruk.engineering_os.feature_flags import FeatureFlagsRuntime
from venruk.platform.eng_capability_registry import reset_eng_capability_registry


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_eng_capability_registry()
    reset_engineering_os_coordinator()
    yield
    reset_eng_capability_registry()
    reset_engineering_os_coordinator()


def test_system_config_manager_snapshot() -> None:
    cfg = SystemConfigManager()
    cfg.set("scan.mode", "fast")
    assert cfg.get("scan.mode") == "fast"
    assert cfg.snapshot() == {"scan.mode": "fast"}


def test_api_gateway_routes_request() -> None:
    gw = APIGatewayRuntime()
    resp = gw.route(APIRequest(method="GET", path="/v1/health", tenant_id="t1"))
    assert resp.status_code == 200
    assert resp.body["path"] == "/v1/health"
    assert gw.apply_rate_limit("t1", "/v1/health") is True
    assert gw.apply_auth("token-abc").tenant_id == "token-abc"


def test_background_service_manager_lifecycle() -> None:
    mgr = BackgroundServiceManager()
    mgr.start_service("scheduler")
    health = mgr.health()
    assert health["scheduler"].status == "running"
    mgr.stop_service("scheduler")
    assert mgr.health()["scheduler"].status == "stopped"


def test_tenant_feature_flag_override(monkeypatch) -> None:
    flags = FeatureFlagsRuntime()
    assert flags.is_enabled("gen6_analytics", tenant_id="acme") is False
    monkeypatch.setenv("VENRUK_FF_ACME_GEN6_ANALYTICS", "true")
    assert flags.is_enabled("gen6_analytics", tenant_id="acme") is True
    assert flags.is_enabled("gen6_analytics", tenant_id="other") is False
