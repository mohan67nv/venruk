"""P6-9 — outcome benchmark dashboard API."""
from __future__ import annotations

from venruk.saas.benchmark_service import MIN_COHORT_SIZE
from venruk.saas.benchmark_store import BenchmarkContribution, OutcomeBenchmarkStore


def _seed_cohort(root) -> None:
    rows = [
        BenchmarkContribution(
            cohort_key="general|medium|tech",
            metric="health_score",
            improvement_pct=12.0 + (index % 3),
            contributed_at="2026-07-01T00:00:00+00:00",
        )
        for index in range(MIN_COHORT_SIZE)
    ]
    OutcomeBenchmarkStore(root).seed_contributions(rows)


def test_benchmark_api_opt_in_and_outcomes(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    root = tmp_path / "repo"
    root.mkdir()
    _seed_cohort(root)

    from fastapi.testclient import TestClient
    from venruk.dashboard.server import app

    client = TestClient(app)
    headers = {"X-Venruk-Subject": "admin", "X-Venruk-Roles": "admin"}
    params = {"project_root_param": str(root)}

    opt_in = client.post(
        "/api/benchmark/opt-in",
        params={**params, "tenant_id": "tenant-a", "enabled": True},
        headers=headers,
    )
    assert opt_in.status_code == 200
    assert opt_in.json()["opt_in"] is True

    contribute = client.post(
        "/api/benchmark/contribute",
        params={
            **params,
            "tenant_id": "tenant-a",
            "before": 60.0,
            "after": 69.0,
        },
        headers=headers,
    )
    assert contribute.status_code == 200
    assert contribute.json()["contributed"] is True

    outcomes = client.get(
        "/api/benchmark/outcomes",
        params={**params, "your_value": 74.0},
        headers=headers,
    )
    assert outcomes.status_code == 200
    benchmark = outcomes.json()["benchmark"]
    assert benchmark["available"] is True
    assert "Repos like yours improved" in benchmark["headline"]
