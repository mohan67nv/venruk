"""P6-15 — worker queue HPA autoscaling tuning."""
from __future__ import annotations

import json
from pathlib import Path

from venruk.platform.worker_autoscaling import recommend_worker_hpa


def test_worker_hpa_recommendation_from_pilot_metrics() -> None:
    runbook = Path("docs/operations/WORKER_AUTOSCALING_RUNBOOK.md")
    manifest = Path("deploy/k8s/worker-hpa.yaml")
    assert runbook.is_file()
    assert manifest.is_file()
    assert "venruk-worker-hpa" in manifest.read_text(encoding="utf-8")

    report = recommend_worker_hpa(
        queue_depth_p95=120,
        worker_cpu_p95_pct=72,
        jobs_per_minute=90,
    )
    assert report["status"] == "passed"
    assert report["hpa"]["maxReplicas"] >= 2
    assert report["hpa"]["targetQueueDepth"] >= 25

    out = Path("docs/architecture/03-integration/phase6/evidence/p6-15-worker-hpa.json")
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
