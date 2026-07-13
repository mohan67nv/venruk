# Worker queue autoscaling runbook (P6-15 / P6-E2)

**Owner:** SaaS/infra  
**Scope:** Redis-backed worker queue + Kubernetes HPA

## Pilot metrics inputs

| Metric | Source | Target |
|---|---|---|
| Queue depth p95 | Redis `LLEN venruk:jobs` over 24h | < 50 steady state |
| Worker CPU p95 | Prometheus / metrics-server | 60–80% |
| Jobs/minute | Job orchestrator audit | Baseline from pilot |

## HPA recommendation

```python
from venruk.platform.worker_autoscaling import recommend_worker_hpa

recommend_worker_hpa(queue_depth_p95=120, worker_cpu_p95_pct=72, jobs_per_minute=90)
```

## Manifest

Apply `deploy/k8s/worker-hpa.yaml` after Postgres store multi-replica validation (see [REPLICAS_RULE.md](../../deploy/k8s/REPLICAS_RULE.md)).

## Rollback

Set `maxReplicas: 1` and `VENRUK_WORKER_MODE=inline` if queue ordering issues appear.

## References

- [P6-4 worker queue evidence](../architecture/03-integration/phase6/P6-4_EVIDENCE.md)
- [worker-cronjob.yaml](../../deploy/k8s/worker-cronjob.yaml)
