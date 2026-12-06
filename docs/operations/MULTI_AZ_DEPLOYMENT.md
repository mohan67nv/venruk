# Multi-AZ deployment guide (P-07 Wave 6)

**Goal:** Run Venruk API, dashboard, and worker cells across multiple availability zones for HA.

## Prerequisites

- Kubernetes 1.28+ with cloud LB (AWS NLB / GCP LB / Azure LB)
- Postgres HA (RDS Multi-AZ, Cloud SQL HA, or Patroni)
- Redis HA (ElastiCache cluster / Memorystore / Redis Sentinel)

## Helm production profile

```bash
helm upgrade --install venruk deploy/helm/venruk \
  -f deploy/helm/venruk/values-production.yaml \
  --namespace venruk --create-namespace
```

Production defaults (Wave 1):

| Cell | Replicas | Notes |
|------|----------|-------|
| API | 3 | Spread with `topologySpreadConstraints` (add in cloud overlay) |
| Dashboard | 2 | Stateless; CDN optional |
| Worker | 4+ | HPA on queue depth |

## Zone spread (cloud overlay)

Add to each Deployment pod spec:

```yaml
topologySpreadConstraints:
  - maxSkew: 1
    topologyKey: topology.kubernetes.io/zone
    whenUnsatisfiable: ScheduleAnyway
    labelSelector:
      matchLabels:
        app: venruk-api
```

## Observability

Import Grafana dashboard from `deploy/observability/grafana/` and Prometheus alerts from `deploy/observability/prometheus/alerts/`.

## DR alignment

- **RPO:** 24h (nightly backup CronJob) — see [DR_RUNBOOK.md](./DR_RUNBOOK.md)
- **RTO:** 4h Team+ single-region — attest via [RTO_RPO_ATTESTATION_TEMPLATE.md](./RTO_RPO_ATTESTATION_TEMPLATE.md)

## Verification

```bash
helm template venruk-prod deploy/helm/venruk \
  -f deploy/helm/venruk/values-production.yaml | grep -c 'kind: Deployment'
kubectl get pods -n venruk -o wide
```
