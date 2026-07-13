# Partner channel deployment guide — P6-8 / P6-E5

**Audience:** Systems integrators, security consultancies, Venruk partners

## Overview

Partners deploy Venruk for customers using certified marketplace connectors, signed org rule packs, and private or regional SaaS cells.

## Certified connector baseline

| Connector | Use case |
|---|---|
| backstage | Developer portal scorecards |
| jira | Finding export + outcome sync |
| pagerduty | Incident routing |
| slack | Fleet and outcome notifications |

Enable via dashboard API:

```bash
curl -X POST "/api/marketplace/connectors/jira/enable" \
  -H "X-Venruk-Subject: partner-admin" -H "X-Venruk-Roles: admin"
```

## Custom rule packs

1. Author declarative rules with `CustomRuleSDK` (pattern + language + severity).
2. Publish signed pack via `RulePackPublisher`.
3. Verify signature before customer rollout.

```python
from venruk.scanners.rulepack.sdk import CustomRuleSpec, CustomRuleSDK
from venruk.scanners.rulepack.publish import RulePackPublisher, sign_rulepack
```

## Deployment patterns

| Pattern | Guide |
|---|---|
| Multi-tenant SaaS | [SAAS_DEPLOYMENT_GUIDE.md](SAAS_DEPLOYMENT_GUIDE.md) |
| Private cell | [PRIVATE_CELL_DEPLOYMENT.md](PRIVATE_CELL_DEPLOYMENT.md) |
| EU residency | `SaaSControlPlane.provision_eu()` |

## Partner checklist

- [ ] Marketplace connectors certified (P6-7 evidence)
- [ ] Customer rule packs signed (P6-8 publish workflow)
- [ ] SIEM audit forward configured (Splunk/Datadog)
- [ ] DPA template reviewed with customer legal ([DPA_TEMPLATE.md](DPA_TEMPLATE.md))

## Support

Partners receive access to procurement scale proof (`P6-5_SCALE_PROOF.md`) and marketplace certification bundle (`p6-7-marketplace-certification.json`).
