# PQP-2: Competitive Benchmark — Completion Report

**Status:** Complete  
**Date:** 2026-06-27  
**Fixture:** R-002 medium-python-app

---

## Executive Summary

PQP-2 compared Venruk against incumbent tools on the PQP-1 medium fixture. Venruk and Semgrep OSS were measured; six competitors were unavailable in the qualification environment. Venruk detected 2 findings in 1.1s; Semgrep detected 0 in 11.1s. **CONDITIONAL PASS** (65/100).

---

## Evidence Index

| Artifact | Path |
|---|---|
| Summary | [evidence/summary.json](./evidence/summary.json) |
| Venruk | [evidence/venruk/](./evidence/venruk/) |
| Semgrep | [evidence/semgrep/](./evidence/semgrep/) |
| Blocked vendors | [evidence/*/status.json](./evidence/) |
| Matrix | [PQP_COMPETITIVE_MATRIX.md](../PQP_COMPETITIVE_MATRIX.md) |

---

## Open V1 Items

1. Install SonarQube, CodeQL, Trivy, Snyk in qualification lab
2. Manual false-positive sampling on shared finding set
3. CodeRabbit/Sourcegraph SaaS evaluation with credentials

---

## Sign-Off

| Role | Verdict | Date |
|---|---|---|
| PQP-2 Executor | Complete | 2026-06-27 |
| Independent Reviewer | CONDITIONAL PASS | 2026-06-27 |
