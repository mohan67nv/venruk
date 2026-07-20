# PQP Competitive Matrix

**Status:** Partial — PQP-2 complete (2/8 vendors measured)  
**Last updated:** 2026-06-27  
**Owner:** PQP-2  
**Fixture:** R-002 medium-python-app (120 Python files)

---

## Results Matrix

*Measured on identical fixture commit. Environment: [PQP-2/evidence/environment.md](./PQP-2/evidence/environment.md)*

| Dimension | Venruk | SonarQube | Semgrep | CodeQL | Trivy | Snyk | CodeRabbit | Sourcegraph |
|---|---|---|---|---|---|---|---|---|
| Coverage (findings) | 2 | — | 0 | — | — | — | — | — |
| Noise (FP rate) | Not sampled | — | Not sampled | — | — | — | — | — |
| Scan time (s) | 1.135 | — | 11.105 | — | — | — | — | — |
| UX score | — | — | — | — | — | — | — | — |
| Explainability | Y (specialist+governance) | — | Partial | — | — | — | — | — |
| Governance | Y (policy pipeline) | — | Partial | — | — | — | — | — |
| Prioritization | Y (risk+reachability) | — | N | — | — | — | — | — |
| Remediation | Y (recommendations) | — | Partial | — | — | — | — | — |

**Legend:** Y = evidenced in Venruk pipeline; N = not observed; — = not measured

---

## Feature Parity Matrix

| Capability | Venruk | SonarQube | Semgrep | CodeQL | Snyk | Sourcegraph |
|---|---|---|---|---|---|---|
| SAST | ✅ Measured | Not run | ✅ Measured (0 findings) | Not run | Not run | Not run |
| SBOM | ✅ (platform) | Not run | Partial | Not run | Not run | — |
| PR gate | ✅ (publish registry) | Not run | Partial | Not run | Not run | — |
| Fleet view | ✅ (PQP-1 fleet) | Not run | — | — | Not run | Not run |
| AI copilot | ✅ (platform) | — | — | Partial | — | Not run |
| Runtime correlation | ✅ (platform) | — | — | — | Partial | — |

---

## Key Observations

1. **Performance:** Venruk full pipeline (1.1s) vs Semgrep scan-only (11.1s) on same 120-file repo
2. **Coverage:** Venruk detected token/secret patterns Semgrep `--config=auto` missed on synthetic fixture
3. **Gap:** 6 competitors require extended qualification lab or SaaS credentials

---

## References

- [PQP-2/COMPLETION_REPORT.md](./PQP-2/COMPLETION_REPORT.md)
- [PQP-2/evidence/summary.json](./PQP-2/evidence/summary.json)
