# PQP-2: Competitive Benchmark — Execution Plan

**Status:** Complete  
**Completion:** 100%  
**Certification:** CONDITIONAL PASS  
**Owner:** Platform Qualification Agent  
**Last updated:** 2026-06-27  
**Fixture:** R-002 medium-python-app (120 files)

---

## Entry Criteria

| # | Criterion | Status |
|---|---|---|
| E1 | Program-level entry criteria met | ✅ |
| E2 | PQP-1 complete | ✅ |
| E3 | EXECUTION.md approved | ✅ |
| E4 | Evidence requirements understood | ✅ |

---

## Execution Steps

- [x] Run Venruk on medium-python-app (same as PQP-1)
- [x] Run Semgrep OSS `--config=auto --json`
- [x] Document unavailable tools with evidence status files
- [x] Update competitive matrix from measured data
- [x] Collect evidence under `evidence/`

---

## Measured Results (medium-python-app)

| Tool | Findings | Scan Time (s) | Available |
|---|---:|---:|---|
| Venruk | 2 (1 critical, 1 high) | 1.135 | ✅ |
| Semgrep OSS | 0 | 11.105 | ✅ |
| SonarQube | — | — | ❌ Not installed |
| CodeQL | — | — | ❌ Not installed |
| Trivy | — | — | ❌ Not installed |
| Snyk | — | — | ❌ Not installed |
| CodeRabbit | — | — | ❌ SaaS only |
| Sourcegraph | — | — | ❌ SaaS only |

---

## Evidence Index

| Evidence ID | Artifact | Status |
|---|---|---|
| E2-01 | `evidence/sonarqube/status.json` | Blocked — not installed |
| E2-02 | `evidence/semgrep/` | Collected |
| E2-03 | `evidence/codeql/status.json` | Blocked |
| E2-04 | `evidence/trivy/status.json` | Blocked |
| E2-05 | `evidence/snyk/status.json` | Blocked |
| E2-06 | `evidence/coderabbit/status.json` | Blocked |
| E2-07 | `evidence/sourcegraph/status.json` | Blocked |
| E2-08 | [PQP_COMPETITIVE_MATRIX.md](../PQP_COMPETITIVE_MATRIX.md) | Updated |
