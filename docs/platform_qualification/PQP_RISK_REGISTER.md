# PQP Risk Register

**Last updated:** 2026-06-27  
**Review cadence:** Weekly during qualification

---

## Risk Status Legend

| Status | Meaning |
|---|---|
| Open | Active risk; mitigation in progress or not started |
| Mitigated | Controls applied; monitoring |
| Closed | Risk no longer applicable |
| Accepted | Review Board accepted; logged in DECISION_LOG |

---

## Initial Risks

| ID | Risk | Severity | PQP | Owner | Status | Mitigation |
|---|---|---|---|---|---|---|
| R-001 | Large repository performance exceeds SLA | High | PQP-5 | Infra Lead | Open | Benchmark on large tier; document limits |
| R-002 | Enterprise deployment (Docker/K8s/auth) not production-ready | Critical | PQP-4 | Platform Lead | Open | Infra qualification track; no GA claim until PASS |
| R-003 | GitHub App scaling / rate limits under fleet load | Medium | PQP-4 | Integrations | Open | Load test with retry metrics |
| R-004 | Security: unauthenticated dashboard API | Critical | PQP-7 | Security Lead | Open | Auth gate before enterprise pilot |
| R-005 | Documentation drift vs frozen architecture | Medium | PQP-9 | Architect | Open | Cross-reference audit in PQP-9 |
| R-006 | Developer experience: IDE extension immaturity | Medium | PQP-3 | DevEx Lead | Open | VS Code v0.2 qualification; JetBrains deferred |
| R-007 | Competitive benchmark unfair comparison | Medium | PQP-2 | PQP-2 Owner | Open | Same repo SHA; documented tool versions |
| R-008 | Draft pre-init reviews treated as certified | Low | Program | Architect | Open | Mark Draft in evidence matrix; re-run under PQP |
| R-009 | DORA metrics are proxies not telemetry | Medium | PQP-4 | Product | Open | Label in export; document in product review |
| R-010 | 1000-repo fleet JSON scalability | High | PQP-5 | Platform Lead | Open | Fleet simulation in PQP-5 |

---

## Severity Definitions

| Severity | Definition |
|---|---|
| Critical | Blocks qualification PASS |
| High | Must resolve or waive before release certification |
| Medium | V1 track; may proceed with documented plan |
| Low | Informational; log only |

---

## New Risk Template

```
| R-NNN | Description | Severity | PQP-N | Owner | Open | Mitigation |
```

Add rows during PQP execution. Link closures to evidence in `PQP-N/evidence/`.

---

## References

- [PQP_DECISION_LOG.md](./PQP_DECISION_LOG.md)
- [PQP_RISK_REGISTER.md](./PQP_RISK_REGISTER.md)
