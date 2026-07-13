# OIDC staging guide — P4-S1 / MRP-12

**Status:** Staging-ready with JWKS verification  
**Depends on:** `SaaSControlPlane`, `verify_oidc_token_with_jwks`

## Flow

```
User → IdP (Okta/Azure AD) → id_token + access_token
     → Venruk SaaSControlPlane.validate_oidc_login
     → JWKS signature verify → SSOSession → TenantStoreRouter
```

## Configure tenant SSO

```python
from venruk.saas.control_plane import SaaSControlPlane
from venruk.saas.persistence import TenantPersistence

cp = SaaSControlPlane(persistence=TenantPersistence("/var/venruk/tenants.json"))
cp.provision("acme", "Acme Corp", region="us-east-1")
cp.configure_sso(
    "acme",
    "oidc",
    {
        "issuer": "https://login.microsoftonline.com/{tenant}/v2.0",
        "audience": "venruk-api-client-id",
        "jwks": {"keys": [...]},  # fetched from IdP /.well-known/jwks.json
    },
)
```

Production deployments fetch JWKS at startup and refresh on `kid` miss. Staging may inline JWKS in tenant metadata for gate tests.

## Claim → RBAC mapping

| Claim | Venruk role |
|---|---|
| `sub` | Identity subject (SSOSession) |
| `tenant_id` / custom claim | Tenant routing |
| `groups` / `roles` | Dashboard RBAC (Organization+ profile) |

## Environment

| Variable | Purpose |
|---|---|
| `VENRUK_SAAS_PERSIST_PATH` | Tenant registry persistence |
| `VENRUK_AUTH_MODE` | `production` on staging dashboard |
| `VENRUK_ENTERPRISE_PROFILE` | Enable tenant middleware |

## Verification checklist

- [ ] JWKS signature validated (`test_oidc_jwks_mrp12.py`)
- [ ] Issuer / audience mismatch rejected
- [ ] Session survives control plane restart
- [ ] Staging dashboard login end-to-end (manual)

See also [SAAS_DEPLOYMENT_GUIDE.md](./SAAS_DEPLOYMENT_GUIDE.md).
