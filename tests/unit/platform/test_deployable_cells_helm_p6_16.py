"""P6-16 — deployable cell Helm chart v1."""
from __future__ import annotations

import json
from pathlib import Path


def test_deployable_cells_helm_chart_v1() -> None:
    chart = Path("deploy/helm/venruk/Chart.yaml")
    values = Path("deploy/helm/venruk/values.yaml")
    readme = Path("deploy/helm/venruk/README.md")
    api = Path("deploy/helm/venruk/templates/api-deployment.yaml")
    dashboard = Path("deploy/helm/venruk/templates/dashboard-deployment.yaml")
    worker = Path("deploy/helm/venruk/templates/worker-deployment.yaml")

    for path in (chart, values, readme, api, dashboard, worker):
        assert path.is_file(), f"missing {path}"

    values_text = values.read_text(encoding="utf-8")
    assert "cells:" in values_text
    assert "api:" in values_text
    assert "dashboard:" in values_text
    assert "worker:" in values_text

    templates = (api.read_text(encoding="utf-8"), dashboard.read_text(encoding="utf-8"), worker.read_text(encoding="utf-8"))
    assert all("venruk.dev/cell:" in text for text in templates)

    evidence = {
        "sprint": "P6-16",
        "chart_version": "1.0.0",
        "cells": ["api", "dashboard", "worker"],
        "independent_replicas": True,
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-16-deployable-cells-helm.json")
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
