# SOC 2 Type II readiness tracker (Phase 6 Layer 4)

## Observation period

**Started:** 2026-07-01 (MRP-14 / ES11)  
**Target Type II:** 2027-Q1  

See [SOC2_OBSERVATION_PROGRESS.md](./SOC2_OBSERVATION_PROGRESS.md) for milestone tracker.

## Control mapping

| SOC2 control | Venruk implementation |
|---|---|
| CC6.1 Logical access | TF-3 RBAC |
| CC7.1 Detection | AuditEmitter, scan.created events |
| CC7.2 Monitoring | Pipeline observability, fleet staleness |
| CC8.1 Change mgmt | Policy engine, PR intelligence gate |

## Vendor trust artifacts

- [ ] SOC 2 Type II report
- [ ] Annual penetration test
- [ ] Bug bounty program
- [x] 99.9% SLA documentation (`docs/operations/SLA_MONITORING_RUNBOOK.md`)
- [x] Incident response runbook (`docs/operations/INCIDENT_RESPONSE_RUNBOOK.md`)
