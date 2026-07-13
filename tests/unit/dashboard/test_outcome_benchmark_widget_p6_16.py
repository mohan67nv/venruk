"""P6-16 — outcome benchmark widget live for design partner."""
from __future__ import annotations

from venruk.saas.reference_outcome_metrics import verify_benchmark_widget_live


def test_outcome_benchmark_widget_api_path(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("VENRUK_AUTH_MODE", "solo")
    root = tmp_path / "repo"
    root.mkdir()

    live = verify_benchmark_widget_live(project_root=root)
    assert live["widget_live"] is True

    from fastapi.testclient import TestClient
    from venruk.dashboard.server import app

    client = TestClient(app)
    headers = {"X-Venruk-Subject": "admin", "X-Venruk-Roles": "admin"}
    params = {
        "project_root_param": str(root),
        "your_value": 31.0,
        "metric": "pr_review_minutes",
        "cohort_key": "fintech|medium|python",
    }

    opt_in = client.post(
        "/api/benchmark/opt-in",
        params={**params, "tenant_id": "design-partner-a", "enabled": True},
        headers=headers,
    )
    assert opt_in.status_code == 200

    outcomes = client.get("/api/benchmark/outcomes", params=params, headers=headers)
    assert outcomes.status_code == 200
    benchmark = outcomes.json()["benchmark"]
    assert benchmark["available"] is True
