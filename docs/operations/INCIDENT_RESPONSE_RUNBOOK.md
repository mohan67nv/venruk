# Incident response runbook (P6-10 / SOC2 CC7)

**Owner:** Security + platform ops  
**Last tabletop:** 2026-07-01 (see `PQP-6/evidence/incident-tabletop-p6-10.json`)

## Severity matrix

| Severity | Examples | Response time | Comms |
|---|---|---|---|
| SEV-1 | SSO outage, cross-tenant data exposure | 15 min | Status page + customer email |
| SEV-2 | Fleet scan backlog, SIEM export failure | 30 min | Internal + affected tenants |
| SEV-3 | Single connector failure, elevated FP rate | 4 hours | Ticket |

## Roles

- **Incident commander** — coordinates response, owns timeline
- **Technical lead** — Venruk platform engineer on-call
- **Comms lead** — status page + customer notifications
- **Scribe** — audit trail in incident record JSON

## Venruk-specific procedures

### SSO / OIDC outage

1. Verify JWKS provider health (`JwksProvider` refresh logs)
2. Fail closed — production mode requires JWKS (`VENRUK_AUTH_MODE=production`)
3. Roll back IdP config change via tenant metadata

### GDPR erasure request during incident

1. Pause bulk purge jobs if store integrity uncertain
2. Use `purge_scans_bulk` only after store health confirmed
3. Emit `scan.bulk_purged` audit envelope

### Fleet staleness spike

1. Check worker queue (`venruk worker run` status)
2. Review `FleetStalenessMonitor` alerts
3. Scale worker concurrency per tenant isolation policy

## Post-incident

- [ ] Root cause documented within 5 business days
- [ ] SOC2 CC7.2 evidence updated
- [ ] Runbook gaps filed as engineering tickets

## References

- [DR_RUNBOOK.md](./DR_RUNBOOK.md)
- [SLA_MONITORING_RUNBOOK.md](./SLA_MONITORING_RUNBOOK.md)
- [SOC2_READINESS.md](../compliance/SOC2_READINESS.md)
