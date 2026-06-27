# Enterprise 24/7 support runbook (P6-12 / P6-E4)

**Owner:** Customer success + platform ops  
**Tier:** Enterprise only (99.9% SLA per [PRODUCT_TIER_AND_ACCESS_MODEL.md](../architecture/04-product/PRODUCT_TIER_AND_ACCESS_MODEL.md))  
**Coverage:** Follow-the-sun — primary US + EU on-call rotation

## Support tiers

| Severity | Definition | First response | Update cadence |
|---|---|---|---|
| **SEV-1** | Production unavailable or data integrity risk | 15 minutes | 30 minutes until mitigated |
| **SEV-2** | Major feature degraded (scan, SSO, fleet) | 1 hour | 2 hours |
| **SEV-3** | Non-critical defect or guidance | 4 business hours | Daily |
| **SEV-4** | How-to, roadmap, enhancement | Next business day | Weekly |

## Channels (Enterprise)

| Channel | Use |
|---|---|
| PagerDuty / phone bridge | SEV-1, SEV-2 |
| Dedicated Slack Connect | All severities |
| support@venruk.dev | Ticket + audit trail |
| `/status` + platform-health API | Customer self-serve during incidents |

## Escalation ladder

1. **L1** — Customer success (triage, known issues, runbook steps)
2. **L2** — Platform on-call (deploy rollback, cell failover, JWKS rotation)
3. **L3** — Engineering lead + CISO (security incidents, data residency breach)
4. **Executive** — VP Eng + CEO for SEV-1 beyond 2 hours

## Runbook cross-links

| Scenario | Runbook |
|---|---|
| Availability / SLA breach | [SLA_MONITORING_RUNBOOK.md](./SLA_MONITORING_RUNBOOK.md) |
| Security incident | [INCIDENT_RESPONSE_RUNBOOK.md](./INCIDENT_RESPONSE_RUNBOOK.md) |
| Production deploy | [CHANGE_MANAGEMENT.md](./CHANGE_MANAGEMENT.md) |
| On-prem / air-gapped | [air-gapped.md](../enterprise/air-gapped.md) |

## Customer communication template (SEV-1)

```
Subject: [Venruk SEV-1] <short title> — investigating

We are investigating <impact>. Scope: <tenants/regions>.
Next update in 30 minutes at <UTC time>.
Status page: https://status.venruk.dev
```

## Quarterly obligations

- Tabletop with top 3 Enterprise accounts (link to incident tabletop evidence)
- Review on-call handoff notes and update this runbook
- Verify `/api/workspace/platform-health` probe from customer VPC (on-prem)

## References

- [P6-12 evidence](../architecture/03-integration/phase6/P6-12_EVIDENCE.md)
- [P6-10 GTM trust evidence](../architecture/03-integration/phase6/P6-10_EVIDENCE.md)
