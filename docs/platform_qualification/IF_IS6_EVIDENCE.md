# IF IS6 — Observability & health evidence (MRP-06 → MRP-08)

**Status:** ✅ Complete  
**Gate:** GATE-B1 (ready/live finalized in MRP-08)

## Exit criteria checklist

| Task | Evidence | Status |
|---|---|---|
| `/health/live` process probe | `api/server.py`, `dashboard/server.py` | ✅ |
| `/health/ready` DB + store deep check | `platform/health.py` | ✅ |
| K8s probes → `/health/ready` | `deploy/k8s/deployment.yaml`, `dashboard.yaml` | ✅ |
| Prometheus `/metrics` | `platform/http_middleware.py` | ✅ |
| Request ID middleware | `X-Request-ID` on responses | ✅ |
| JSON logging in container entry | `scripts/docker-entrypoint.sh` | ✅ |
| Ready fails when DB unreachable | `test_health_observability_mrp06.py` | ✅ |
| Dashboard probes unauthenticated | `test_gate_b1_auth_staging_mrp08.py` | ✅ |
| Pool gauge on `/metrics` | `venruk_db_pool_checked_out` in middleware | ✅ |

## Probe contract

- **Live:** returns 200 when process is up; no dependency checks.
- **Ready:** returns 503 when configured Postgres is unreachable or store backend fails; returns 200 with `store: uninitialized` when project root is writable but no scans exist (CI-friendly).

## Tests

```bash
pytest tests/unit/platform/test_health_observability_mrp06.py -v
pytest tests/unit/dashboard/test_gate_b1_auth_staging_mrp08.py::test_health_probes_unauthenticated_in_production -v
```

## Deferred to Wave C (GATE-C1 observability stack)

OpenTelemetry auto-instrumentation via env (`VENRUK_OTEL_ENABLED`) ships with full observability stack in MRP-12 / GATE-C1 per master plan condition #4.
