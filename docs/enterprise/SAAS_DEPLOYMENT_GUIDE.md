# Managed SaaS deployment guide — ES10 / MRP-11

**Status:** POC (90-day trial)  
**Depends on:** IF IS10 tenant persistence, Alembic `0003`, `VENRUK_SAAS_PERSIST_PATH`

## Architecture

```
Tenant → SaaSControlPlane → TenantStoreRouter → IntelligenceStore (filesystem or Postgres)
         ↓
      OIDC login (JWKS verification — see OIDC_STAGING_GUIDE.md)
```

## Environment

| Variable | Purpose |
|---|---|
| `VENRUK_SAAS_PERSIST_PATH` | File-backed tenant registry (dev/POC) |
| `VENRUK_STORE_BACKEND` | `postgresql` for production store |
| `VENRUK_ENTERPRISE_PROFILE` | Enable tenant-scoped store routing on API |
| `VENRUK_AUTH_MODE` | `production` for JWT on API/dashboard |

## POC checklist

- [ ] Provision tenant via `SaaSControlPlane.provision`
- [ ] Configure OIDC metadata (`configure_sso`)
- [ ] Set persistence path or run Alembic `0003`
- [ ] Deploy API + dashboard with enterprise middleware
- [ ] Verify tenant survives control plane restart

Cross-ref: [LLM governance](LLM_GOVERNANCE.md), [air-gapped mode](air-gapped.md)
