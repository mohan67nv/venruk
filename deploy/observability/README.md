# Venruk observability pack (P-07 Wave 2)

Ship with Helm/K8s deployments. Venruk Face remains the **product** dashboard;
this pack is for **SRE/on-call** operating the Venruk service.

| Artifact | Purpose |
|----------|---------|
| `prometheus/scrape-config.yaml` | Static scrape jobs for API + dashboard `/metrics` |
| `prometheus/alerts/venruk.yaml` | Alert rules: error rate, queue depth, DLQ |
| `grafana/venruk-platform-dashboard.json` | Importable Grafana dashboard |

## Metrics exposed

From `GET /metrics` on API and dashboard cells:

- `http_requests_total`, `http_request_duration_seconds_*`, `http_request_errors_total`
- `venruk_worker_queue_depth`, `venruk_worker_dlq_total`
- `venruk_db_pool_checked_out`

## Quick start

```bash
# Import dashboard (Grafana UI → Dashboards → Import)
# Upload grafana/venruk-platform-dashboard.json

# Prometheus: merge scrape-config.yaml into your prometheus.yml
# Load alerts: prometheus/alerts/venruk.yaml
```

Helm profiles enable Prometheus pod annotations when `observability.prometheus.scrape: true`.

See [SLA_MONITORING_RUNBOOK.md](../../operations/SLA_MONITORING_RUNBOOK.md).
