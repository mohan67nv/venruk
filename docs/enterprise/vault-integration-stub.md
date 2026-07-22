# Vault integration stub (P-07 Wave 5)

**Status:** Documented path — not wired in GA Helm chart.

Enterprise customers may inject secrets via **External Secrets Operator** or Vault Agent instead of static `kubectl create secret`.

## Recommended pattern

```yaml
apiVersion: external-secrets.io/v1beta1
kind: ExternalSecret
metadata:
  name: venruk-secrets
  namespace: venruk
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: vault-backend
    kind: ClusterSecretStore
  target:
    name: venruk-secrets
  data:
    - secretKey: DATABASE_URL
      remoteRef:
        key: venruk/production/database
        property: url
    - secretKey: REDIS_URL
      remoteRef:
        key: venruk/production/redis
        property: url
```

Helm production profile sets `secrets.enabled: true`, `secrets.create: false`, and `secrets.existingSecret: venruk-secrets` — the ExternalSecret creates the target Secret consumed by all cells.

## Rotation

Vault dynamic credentials or manual rotation per [SECRETS_ROTATION_RUNBOOK.md](../operations/SECRETS_ROTATION_RUNBOOK.md).

## GA scope

- ✅ K8s Secret reference in Helm (`envFrom.secretRef`)
- ✅ Rotation runbook
- ◻ Vault Agent sidecar — post-GA (P-08)
