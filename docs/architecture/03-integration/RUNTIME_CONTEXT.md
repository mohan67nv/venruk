# Runtime context layer (MRP-07 / AR AS7)

Provider-neutral runtime integration uses typed signals instead of ad hoc dicts.

## Domain models (`integrations/runtime/models.py`)

| Type | Purpose |
|---|---|
| `RuntimeSignal` | Normalized event from Datadog, Sentry, K8s, webhooks |
| `RuntimeContext` | Aggregate attached to correlation + workspace `runtime.v1` |
| `ServiceIdentity` | Workload/service name, namespace, cluster |
| `DeploymentContext` | Commit SHA, branch, linked service |
| `RuntimeCorrelationEvidence` | Needles + matched finding IDs |

## Flow

```
Provider payload → hook/enricher → RuntimeSignal
RuntimeSignal → RuntimeCorrelator → CorrelatedFinding[]
Workspace subdoc runtime.v1 ← RuntimeIntegrationBridge (TTL cache)
```

## Rules

1. New runtime providers must emit `RuntimeSignal` (or map to it in the hook).
2. K8s inventory enricher extracts deployment names, container images, namespace needles.
3. `RuntimeIntegrationBridge` caches workspace builds for 60s; invalidates on `WORKSPACE_CREATED`.

## Cross-ref

- K8s needle extraction: IR S6 (`integrations/runtime/kubernetes.py`)
- Workspace subdocuments: `docs/architecture/contracts/workspace_subdocuments.md`
