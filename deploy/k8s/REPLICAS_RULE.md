# K8s replica rule (IF-CR-4 / MRP-08)

Until the shared Postgres intelligence store is proven under concurrent writers:

1. **`replicas: 1`** on API and dashboard Deployments.
2. **HPA `maxReplicas: 1`** — do not scale horizontally with filesystem-backed store.
3. After IF IS5 RLS + Postgres store validated at scale, raise HPA max and document in ADR.

Compose local stack uses a single API + single dashboard instance by default.

When `VENRUK_STORE_BACKEND=postgresql` is set (MRP-07), migrations run via entrypoint before uvicorn starts.
