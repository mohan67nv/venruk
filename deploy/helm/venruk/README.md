# Venruk Helm chart v1 (P6-16)

Deployable cells per [DEPLOYABLE_CELLS.md](../../../docs/architecture/DEPLOYABLE_CELLS.md):

| Cell | Template | Scale key |
|---|---|---|
| API | `templates/api-deployment.yaml` | `cells.api.replicas` |
| Dashboard | `templates/dashboard-deployment.yaml` | `cells.dashboard.replicas` |
| Worker | `templates/worker-deployment.yaml` | `cells.worker.replicas` |

CLI ships as the container image entrypoint for CI/laptop — not a K8s Deployment.

## Install

Base values:

```bash
helm upgrade --install venruk deploy/helm/venruk \
  --namespace venruk --create-namespace \
  -f deploy/helm/venruk/values.yaml
```

### Environment profiles (P-07)

| Profile | Values file | Namespace |
|---------|-------------|-----------|
| Dev | `values-dev.yaml` | `venruk-dev` |
| Staging | `values-staging.yaml` | `venruk-staging` |
| Production | `values-production.yaml` | `venruk` |

```bash
helm upgrade --install venruk-staging deploy/helm/venruk \
  --namespace venruk-staging --create-namespace \
  -f deploy/helm/venruk/values-staging.yaml
```

CI validates profiles via `.github/workflows/staging-deploy-validate.yml`.

### Secrets (P-07 Wave 5)

Production expects operator-managed Secret `venruk-secrets` (`secrets.create: false`). Dev profile can render a placeholder Secret via `values-dev.yaml`. See [SECRETS_ROTATION_RUNBOOK.md](../../../docs/operations/SECRETS_ROTATION_RUNBOOK.md).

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
