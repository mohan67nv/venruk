# PQP Competitive Matrix

**Status:** Initialized — no benchmark results  
**Last updated:** 2026-06-27  
**Owner:** PQP-2

---

## Purpose

Compare Venruk against incumbent tools on the **same repository fixture** (see [PQP_REPOSITORY_MATRIX.md](./PQP_REPOSITORY_MATRIX.md)). No benchmark results until PQP-2 executes.

---

## Competitors

| Vendor | Product | Primary Use |
|---|---|---|
| SonarQube | SonarQube / SonarCloud | Quality + security gates |
| Semgrep | Semgrep OSS / App | Custom SAST rules |
| GitHub | CodeQL | Semantic security analysis |
| Aqua | Trivy | Container + dependency scanning |
| Snyk | Snyk Open Source | Dependency + container vulns |
| CodeRabbit | CodeRabbit | AI PR review |
| Sourcegraph | Cody + Search | Code search + AI |

---

## Comparison Dimensions

| Dimension | Metric Type | Evidence |
|---|---|---|
| Coverage | Findings count by category | PQP-2/evidence/ |
| Noise | False positive rate (sampled) | Manual review log |
| Performance | Scan duration (same repo) | metrics.json |
| UX | Developer task completion time | Timed recordings |
| Developer Trust | Survey score 1–5 | survey/ |
| Explainability | Can finding be explained with evidence? | Y/N per sample |
| Remediation | Actionable fix suggestion rate | Sample audit |
| Governance | Policy gate support | Feature matrix |
| Multi-surface | CLI / IDE / CI / dashboard | Feature matrix |

---

## Results Matrix (Placeholder)

*Populate when PQP-2 completes. Use same repository ID from repository matrix.*

| Dimension | Venruk | SonarQube | Semgrep | CodeQL | Trivy | Snyk | CodeRabbit | Sourcegraph |
|---|---|---|---|---|---|---|---|---|
| Coverage | — | — | — | — | — | — | — | — |
| Noise (FP rate) | — | — | — | — | — | — | — | — |
| Scan time (s) | — | — | — | — | — | — | — | — |
| UX score | — | — | — | — | — | — | — | — |
| Explainability | — | — | — | — | — | — | — | — |
| Governance | — | — | — | — | — | — | — | — |

---

## Feature Parity Matrix (Placeholder)

| Capability | Venruk | SonarQube | Semgrep | CodeQL | Snyk | Sourcegraph |
|---|---|---|---|---|---|---|
| SAST | TBD | TBD | TBD | TBD | Partial | — |
| SBOM | TBD | Partial | Partial | Partial | TBD | — |
| PR gate | TBD | TBD | TBD | TBD | TBD | — |
| Fleet view | TBD | Partial | — | — | Partial | TBD |
| AI copilot | TBD | — | — | Partial | — | TBD |
| Runtime correlation | TBD | — | — | — | Partial | — |

---

## Execution Notes

1. Run all tools on identical commit SHA.
2. Record environment in `PQP-2/evidence/environment.md`.
3. Store raw outputs per vendor under `PQP-2/evidence/<vendor>/`.
4. Update this matrix only from measured evidence.

---

## References

- [PQP-2/EXECUTION.md](./PQP-2/EXECUTION.md)
- [PQP_EVIDENCE_MATRIX.md](./PQP_EVIDENCE_MATRIX.md) — E2-* rows
