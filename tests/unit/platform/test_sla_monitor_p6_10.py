"""P6-10 — SLA monitor and platform health API."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.slo_monitor import get_sla_monitor, reset_sla_monitor


def test_sla_monitor_tracks_availability_and_platform_health() -> None:
    reset_sla_monitor()
    monitor = get_sla_monitor()
    for _ in range(999):
        monitor.record(status_code=200)
    monitor.record(status_code=500)

    health = monitor.platform_health()
    assert health["enterprise_sla_target_pct"] == 99.9
    assert health["availability_pct"] >= 99.8
    assert any(item["name"] == "enterprise_api_availability" for item in health["slos"])

    evidence = {
        "sprint": "P6-10",
        "availability_pct": health["availability_pct"],
        "enterprise_sla_met": health["enterprise_sla_met"],
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-10-sla-status.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")


def test_platform_health_api(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    reset_sla_monitor()
    get_sla_monitor().record(status_code=200)

    from fastapi.testclient import TestClient
    from venruk.dashboard.server import app

    client = TestClient(app)
    response = client.get(
        "/api/workspace/platform-health",
        headers={"X-Venruk-Subject": "admin", "X-Venruk-Roles": "admin"},
    )
    assert response.status_code == 200
    assert response.json()["health"]["enterprise_sla_target_pct"] == 99.9

    status_page = client.get("/status")
    assert status_page.status_code == 200
    assert "Venruk Platform Status" in status_page.text
