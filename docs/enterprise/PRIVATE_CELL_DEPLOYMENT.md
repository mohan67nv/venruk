# Private cell deployment guide — P6-6 / ES10

**Status:** Enterprise  
**Audience:** Platform operators, private-cloud architects

## Overview

A **private cell** is a dedicated Venruk deployment where all tenant data remains within customer-controlled infrastructure (on-prem or dedicated cloud). Public multi-tenant cells (`us-east-1`, `eu-west-1`, `ap-southeast-1`) are not used.

## Architecture

```text
Customer VPC / on-prem
  ├── venruk-api (VENRUK_ENTERPRISE_PROFILE=1)
  ├── venruk-worker (VENRUK_WORKER_MODE=consumer)
  ├── Redis queue (optional)
  ├── PostgreSQL or filesystem store
  └── Tenant cell: region=on-prem, data_residency=other|eu|us
```

## Provisioning

```python
from venruk.saas.control_plane import SaaSControlPlane

plane = SaaSControlPlane()
tenant = plane.provision_private_cell("bank-1", "Private Bank", data_residency="eu")
```

## Required environment

| Variable | Value |
|---|---|
| `VENRUK_ENTERPRISE_PROFILE` | `1` |
| `VENRUK_AUTH_MODE` | `production` |
| `VENRUK_STORE_BACKEND` | `postgresql` or `filesystem` |
| `VENRUK_QUEUE_BACKEND` | `redis` or `memory` |
| `VENRUK_WORKER_MODE` | `consumer` |

## Network isolation

- Block egress to public Venruk SaaS endpoints.
- OIDC IdP hosted in customer domain.
- Audit logs retained in customer SIEM (`/api/v1/admin/gdpr/export`).

## Residency verification

```python
demo = plane.residency_demo("bank-1", cloud_region="on-prem")
assert demo["active_cell"]["private"] is True
```

## References

- [SAAS_DEPLOYMENT_GUIDE.md](SAAS_DEPLOYMENT_GUIDE.md)
- [OIDC_STAGING_GUIDE.md](OIDC_STAGING_GUIDE.md)
- [DPA_TEMPLATE.md](DPA_TEMPLATE.md)
