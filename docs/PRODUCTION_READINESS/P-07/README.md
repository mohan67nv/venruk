# Sprint P-07 — Cloud Platform

**Status:** **IN PROGRESS** (Wave 0 kickoff)  
**Master plan:** [§ P-07](../99_MASTER_PRODUCTION_SPRINT_PLAN.md#sprint-p-07--cloud-platform)  
**Intel schema spec:** [INTEL_B2_SCHEMA_SPEC.md](../INTEL_B2_SCHEMA_SPEC.md)

---

## Sprint goal

Deployable, observable, recoverable Kubernetes operations — Helm, metrics, backups, CI/CD release path.

---

## Master-plan deliverables (summary)

1. Helm values dev/staging/production
2. CI/CD staging auto-deploy; production manual + `check-full`
3. Observability dashboards + alerting
4. Backup/restore runbook with proof
5. Air-gap bundle (G-12)
6. Secrets management path

Full list: master plan § P-07.

---

## INTEL Bucket 2 — approved scope

| ID | Deliverable | Output |
|----|-------------|--------|
| **INTEL-B2-7** | OTel-compatible `TelemetryIngestPort` protocol stub + design note | `platform/observability.py`, [OBSERVABILITY_INTEL_B2.md](./OBSERVABILITY_INTEL_B2.md) |

**No runtime self-healing loop at GA** — stub only; unlocks post-GA C2.

---

## Acceptance (INTEL)

- [ ] `TelemetryIngestPort` documents OTLP 1.x ingest contract
- [ ] Stub importable; zero production traffic required at GA
- [ ] P-07 observability doc references B2-7 for C2 roadmap

---

## Dependencies

**P-06** application hardening

---

END
