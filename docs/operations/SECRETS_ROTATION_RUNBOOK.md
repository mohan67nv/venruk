# Secrets rotation runbook (P-07 Wave 5)

**Scope:** Kubernetes `venruk-secrets` used by API, dashboard, and worker cells.

## Secret keys

| Key | Purpose | Rotation cadence |
|-----|---------|------------------|
| `DATABASE_URL` | Postgres connection | 90 days |
| `REDIS_URL` | Queue backend | 90 days |
| `VENRUK_JWT_SECRET` | Session signing | 30 days |
| `STRIPE_API_KEY` | Billing (SaaS) | On compromise / vendor rotation |

## Pre-rotation

1. Confirm backup CronJob succeeded (`kubectl get cronjob venruk-backup -n venruk`).
2. Run restore drill in staging: `./scripts/backup/run_restore_drill.sh`.
3. Announce maintenance window if DB credential rotation requires reconnect.

## Rotation procedure

```bash
# 1. Create new secret version (production — operator-managed, not Helm values)
kubectl create secret generic venruk-secrets-next \
  --from-literal=DATABASE_URL='postgresql://...' \
  --from-literal=REDIS_URL='redis://...' \
  -n venruk --dry-run=client -o yaml | kubectl apply -f -

# 2. Rolling restart cells to pick up envFrom
kubectl rollout restart deployment/venruk-api deployment/venruk-dashboard deployment/venruk-worker -n venruk
kubectl rollout status deployment/venruk-api -n venruk

# 3. Retire old secret after health checks pass
kubectl delete secret venruk-secrets -n venruk
kubectl get secret venruk-secrets-next -n venruk -o yaml | \
  sed 's/name: venruk-secrets-next/name: venruk-secrets/' | kubectl apply -f -
kubectl delete secret venruk-secrets-next -n venruk
```

## Verification

```bash
kubectl exec -n venruk deploy/venruk-api -- wget -qO- http://127.0.0.1:8080/health/ready
uv run pytest tests/unit/platform/test_secrets_helm_p07_wave5_green.py -q
```

## Vault (enterprise)

For HashiCorp Vault integration, see [vault-integration-stub.md](../enterprise/vault-integration-stub.md).
