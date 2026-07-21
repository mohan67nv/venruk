"""P-07 Wave 2 — observability pack (Grafana + Prometheus alerts)."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

from venruk.platform.http_middleware import METRICS, update_worker_queue_metrics
from venruk.platform.queue_backend import InMemoryQueueBackend, QueueEnvelope


def test_observability_pack_artifacts_exist() -> None:
    root = Path("deploy/observability")
    assert (root / "README.md").is_file()
    assert (root / "prometheus/scrape-config.yaml").is_file()
    assert (root / "prometheus/alerts/venruk.yaml").is_file()
    assert (root / "grafana/venruk-platform-dashboard.json").is_file()


def test_grafana_dashboard_covers_latency_queue_errors() -> None:
    payload = json.loads(
        Path("deploy/observability/grafana/venruk-platform-dashboard.json").read_text(
            encoding="utf-8"
        )
    )
    assert payload["title"] == "Venruk Platform Ops"
    assert payload["uid"] == "venruk-platform-ops"
    exprs = [target["expr"] for panel in payload["panels"] for target in panel.get("targets", [])]
    joined = "\n".join(exprs)
    assert "http_request_duration_seconds" in joined
    assert "http_request_errors_total" in joined
    assert "venruk_worker_queue_depth" in joined


def test_prometheus_alert_rules_load() -> None:
    alerts = yaml.safe_load(
        Path("deploy/observability/prometheus/alerts/venruk.yaml").read_text(encoding="utf-8")
    )
    names = [rule["alert"] for group in alerts["groups"] for rule in group["rules"]]
    assert "VenrukHighErrorRate" in names
    assert "VenrukWorkerQueueDepthHigh" in names
    assert "VenrukDeadLetterQueueNonZero" in names


def test_metrics_render_includes_worker_queue_gauges() -> None:
    METRICS.set_worker_queue_metrics(queue_depth=1, dlq_count=2)
    body = METRICS.render()
    assert "venruk_worker_queue_depth 1" in body
    assert "venruk_worker_dlq_total 2" in body


def test_update_worker_queue_metrics_reads_backend(monkeypatch) -> None:
    backend = InMemoryQueueBackend()
    backend.enqueue(QueueEnvelope(job_id="job-1", tenant_id="t1", job_type="scan", payload={}))
    monkeypatch.setattr(
        "venruk.platform.queue_backend.resolve_queue_backend",
        lambda: backend,
    )
    update_worker_queue_metrics()
    body = METRICS.render()
    assert "venruk_worker_queue_depth 1" in body
