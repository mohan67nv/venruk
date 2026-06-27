# Wave A — Foundation Execution Tracker

**Status:** GATE-A1 PASS  
**Master plan:** [PQP_MASTER_REMEDIATION_PLAN.md](../../platform_qualification/PQP_MASTER_REMEDIATION_PLAN.md)  
**Wave gate:** GATE-A1 at end of MRP-04  
**Started:** 2026-06-27  
**MRP-01 signed off:** 2026-06-27 (17 new regression tests passing)  
**MRP-02 signed off:** 2026-06-27 (`make check` green — 38 gate tests)  
**MRP-03 signed off:** 2026-06-27  
**MRP-04 signed off:** 2026-06-27 — [GATE-A1 report](../../enterprise/GATE_A1_SCANNER_REPORT.md)

---

## Wave A scope (MRP-01 → MRP-04)

| Sprint | Weeks | Status |
|---|---|---|
| MRP-01 | 1–2 | 🟢 Signed off |
| MRP-02 | 3–4 | 🟢 Signed off |
| MRP-03 | 5–6 | 🟢 Signed off |
| MRP-04 | 7–8 | 🟢 Signed off (GATE-A1) |

---

## MRP-04 checklist (W7–8)

| ID | Deliverable | Epic | Status |
|---|---|---|---|
| WA-M04-01 | ES4 `--with` runners (semgrep, trivy, gitleaks) | MR-E02 | 🟢 |
| WA-M04-02 | External ingest + gitleaks parser | MR-E02 | 🟢 |
| WA-M04-03 | GATE-A1 recall ≥60% (manifest v4) | MR-E01 | 🟢 |
| WA-M04-04 | Java/Go beta corpus tests | MR-E01 / ES3 | 🟢 |
| WA-M04-05 | MCP golden path (explain, impact, policy) | MR-E10 / P3-S3 | 🟢 |
| WA-M04-06 | FP review protocol (P2-S3) | MR-E19 | 🟢 |
| WA-M04-07 | Capability taxonomy RFC + resolver (AS3) | MR-E15 | 🟢 |
| WA-M04-08 | Integration Catalog v1 (3 certified runners) | MR-E02 | 🟢 |
| WA-M04-09 | GATE-A1 sign-off report | MR-E01 | 🟢 |

---

## MRP-02 checklist (W3–4)

| ID | Deliverable | Epic | Status |
|---|---|---|---|
| WA-M02-01 | OWASP pack v1 (13 samples) + recall gate | MR-E01 / ES1 | 🟢 |
| WA-M02-02 | SCANNER_BASELINE_V1.md published | MR-E01 | 🟢 |
| WA-M02-03 | Scanner benchmark CI workflow | MR-E01 / ENT-SC-2 | 🟢 |
| WA-M02-04 | IR S1 `make check` scoped CI gate | MR-E03 | 🟢 |
| WA-M02-05 | WorkspaceService.build() + surface routing | MR-E04 / P10-S1 | 🟢 |
| WA-M02-06 | VS Code golden path + smoke tests | MR-E10 / P3-S1 | 🟢 |
| WA-M02-07 | Onboarding runbook (P9-S0) | MR-E20 | 🟢 |
| WA-M02-08 | Competitive matrix v2 (Venruk runs) | MR-E19 / P2-S1 | 🟢 |
| WA-M02-09 | ES2 taint start documented | MR-E01 | 🟢 |
| WA-M02-10 | Taint / Java — deferred full impl to MRP-03 | — | 🟢 |

---

## MRP-03 checklist (W5–6)

| ID | Deliverable | Epic | Status |
|---|---|---|---|
| WA-M03-01 | Taint T1 corpus + benchmark harness | MR-E01 / ES2 | 🟢 |
| WA-M03-02 | SCANNER_BASELINE_V2.md | MR-E01 | 🟢 |
| WA-M03-03 | Java/Go beta rules + fixtures | MR-E01 / ES3 | 🟢 |
| WA-M03-04 | OSS runners design (ES4) | MR-E02 | 🟢 |
| WA-M03-05 | IR S2 orchestrator parity + plugin loader | MR-E03 / MR-E04 | 🟢 |
| WA-M03-06 | from_pipeline deprecation warning | MR-E04 | 🟢 |
| WA-M03-07 | Dashboard golden path test + doc | MR-E10 / P3-S2 | 🟢 |
| WA-M03-08 | Semgrep parity analysis | MR-E19 / P2-S2 | 🟢 |
| WA-M03-09 | ADR-013 Job orchestration seam | MR-E15 / P10-S2 | 🟢 |
| WA-M03-10 | GATE-A1 prep (60% recall target MRP-04) | MR-E01 | 🟢 |

---

## MRP-01 checklist (W1–2)

| ID | Deliverable | Epic | Status |
|---|---|---|---|
| WA-M01-01 | ADR-010 Scanner Baseline First | MR-E01 | 🟢 |
| WA-M01-02 | ADR-011 OSS Integration Hub | MR-E02 | 🟢 |
| WA-M01-03 | ADR-012 WorkspaceService seam | MR-E04 | 🟢 |
| WA-M01-04 | Scanner benchmark harness + corpus | MR-E01 | 🟢 |
| WA-M01-05 | Large-repo seed vulnerabilities | MR-E01 / P1-G1-01 | 🟢 |
| WA-M01-06 | CLI: `info <path>`, `config show` | MR-E10 / P3-G3-01 | 🟢 |
| WA-M01-07 | IR S0 regression tests (GitLab, MCP) | MR-E03 | 🟢 |
| WA-M01-08 | Competitive qualification lab bootstrap | MR-E19 / P2-S0 | 🟢 |
| WA-M01-09 | Scanner Depth Scorecard + Integration Catalog | MR-E01 | 🟢 |
| WA-M01-10 | S0 baseline snapshot | MR-E03 | 🟢 |

---

## GATE-A1 criteria (end MRP-04)

- [x] Native recall ≥60% OR composed ≥80% on OWASP corpus (100% native on 16-sample manifest)
- [x] `make check` in CI on every PR (scoped Wave A gate — MRP-02)
- [x] Orchestrator hub merged (IR S2 — WorkspaceService on production surfaces)
- [x] ES4 `--with` runners shipped

---

## Progressive CI expansion (Wave A → B)

Roadmap for expanding `make check` scope. Path lists: `scripts/ci/*-gate-paths.txt`.

| Milestone | Lint / format scope | Tests | Typecheck | Benchmark |
|---|---|---|---|---|
| **MRP-04** ✅ | Deliverables + external runners + devex | 47 scoped tests | 3 modules | Recall ≥60%, taint 100% |
| **MRP-05** | + `app/`, `pipeline/` | + orchestrator CLI | + scan pipeline | Same gates |
| **MRP-06** | + `core/`, `stages/`, CLI commands | + full CLI integration | + core | Same gates |
| **MRP-07** | + `intelligence/` (remove N ignores) | Re-enable dedup tests | + intelligence | FP protocol run |
| **MRP-08** | Full `src/` + `tests/` | Full `pytest tests/` | Full `src/venruk` | Composed benchmark |
| **Final** | `make check` == `make check-full` | Zero exclusions | Strict repo-wide | All gates |

Documentation: [ONBOARDING.md](../../engineering/ONBOARDING.md), [TECHNICAL_DEBT.md](../../engineering/TECHNICAL_DEBT.md)

---

## Scoped CI exit criteria

Remove scoped gate when **all** are true:

1. `ruff check src/ tests/` — zero errors  
2. `pytest tests/` — zero failures  
3. `mypy src/venruk` — strict pass  
4. `make check` and `make check-full` equivalent  
5. [EXCLUDED_TESTS.md](../../engineering/EXCLUDED_TESTS.md) — zero open rows  

Until then: new code in gate paths must stay clean; scanner benchmarks never regress.

---

## Finding disposition log (Wave A)

Updates after each master sprint sign-off. See [FINDING_TRACEABILITY_MATRIX.md](../FINDING_TRACEABILITY_MATRIX.md).
