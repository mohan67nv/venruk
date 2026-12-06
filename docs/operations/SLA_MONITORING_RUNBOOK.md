# SLA monitoring runbook (P6-10)

**Owner:** Platform ops  
**Enterprise SLA:** 99.9% API availability (`enterprise_api_availability` SLO)

## Monitoring

| Signal | Source | Alert threshold |
|---|---|---|
| API availability | `GET /api/workspace/platform-health` | `< 99.9%` rolling 1h |
| Error budget burn | `error_budget_remaining_pct` in platform-health | `< 25%` |
| Probe failures | `/health/live`, `/health/ready` | Any non-200 |
| Adaptive compose p95 | `GET /api/composition/metrics` | `> 500ms` |
| HTTP 5xx rate | Prometheus `http_request_errors_total` | `> 5%` for 10m — see `deploy/observability/prometheus/alerts/venruk.yaml` |
| Worker queue depth | Prometheus `venruk_worker_queue_depth` | `> 100` for 15m |
| DLQ backlog | Prometheus `venruk_worker_dlq_total` | `> 0` for 5m |

Grafana dashboard: import `deploy/observability/grafana/venruk-platform-dashboard.json`.

## Escalation

1. **SEV-1** — availability below 99.5% for 15 minutes → page on-call, open incident channel.
2. **SEV-2** — single-region degradation or compose p95 breach → notify platform lead within 30 minutes.
3. **SEV-3** — elevated 5xx on non-critical routes → ticket + next business day review.

## Response checklist

- [ ] Confirm scope (tenant, region, route) via platform-health JSON
- [ ] Check recent deploys (GitHub Actions production-release workflow)
- [ ] Review audit log `.venruk/store/audit.jsonl` for correlated events
- [ ] Post customer update on `/status` page within 60 minutes (SEV-1)

## References

- [INCIDENT_RESPONSE_RUNBOOK.md](./INCIDENT_RESPONSE_RUNBOOK.md)
- [docs/slo.md](../slo.md)
