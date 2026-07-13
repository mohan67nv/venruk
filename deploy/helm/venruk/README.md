# Venruk Helm chart v1 (P6-16)

Deployable cells per [DEPLOYABLE_CELLS.md](../../../docs/architecture/DEPLOYABLE_CELLS.md):

| Cell | Template | Scale key |
|---|---|---|
| API | `templates/api-deployment.yaml` | `cells.api.replicas` |
| Dashboard | `templates/dashboard-deployment.yaml` | `cells.dashboard.replicas` |
| Worker | `templates/worker-deployment.yaml` | `cells.worker.replicas` |

CLI ships as the container image entrypoint for CI/laptop — not a K8s Deployment.

## Install

```bash
helm upgrade --install venruk deploy/helm/venruk \
  --namespace venruk --create-namespace \
  -f deploy/helm/venruk/values.yaml
```

## Independent replica counts

```yaml
cells:
  api:
    replicas: 3
  dashboard:
    replicas: 2
  worker:
    replicas: 4
```

## References

- Raw manifests: `deploy/k8s/`
- Worker HPA: `deploy/k8s/worker-hpa.yaml`
- P6-16 evidence: `docs/architecture/03-integration/phase6/P6-16_EVIDENCE.md`
