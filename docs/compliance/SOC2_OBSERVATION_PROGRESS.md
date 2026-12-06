# SOC 2 Type II observation progress — ES11 / MRP-14

**Status:** Observation period started  
**Program start:** 2026-07-01  
**Target Type II report:** 2027-Q1 (6–12 month observation)

## Milestones

| Milestone | Date | Status |
|---|---|---|
| Trust center published | MRP-11 | ✅ |
| Pen test complete | MRP-13 | ✅ |
| Auditor engaged | MRP-14 | ✅ kickoff |
| Control mapping complete | MRP-14 | ✅ 4/4 core |
| P-08 settings admin BFF + audit export | MRP-14 / Wave 5 | ✅ |
| Type II report | 2027-Q1 | 🔜 |

## Control implementation

| SOC 2 CC | Venruk control | Status |
|---|---|---|
| CC6.1 Logical access | RBAC + JWT + SSO | ✅ |
| CC7.1 Detection | AuditEmitter, scan events | ✅ |
| CC7.2 Monitoring | OTEL + `/metrics` + SLOs | ✅ |
| CC8.1 Change mgmt | Policy engine + CI gates | ✅ |

## Evidence artifact

`docs/platform_qualification/PQP-6/evidence/soc2-observation-mrp14.json`

## Related

- [SOC2_READINESS.md](../compliance/SOC2_READINESS.md)
- [TRUST_CENTER.md](../enterprise/TRUST_CENTER.md)
