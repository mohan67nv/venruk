# Scanner comparison — composed vs native (internal preview)

**MRP-10 / ES8 — ENT-SC-5**

| Capability | Venruk composed | Semgrep-only | CodeQL composed |
|---|---|---|---|
| Python SAST | ✅ native + Semgrep | ✅ | ✅ (separate workflow) |
| Secrets | ✅ native + Gitleaks path | — | — |
| SBOM / deps | ✅ OSV + enricher | — | partial |
| SARIF import | ✅ MRP-07 normalizer | ✅ export only | ✅ |
| Policy gates | ✅ unified engine | partial | partial |

**Where Venruk wins:** single workspace + policy + fleet orchestration seam.  
**Where we compose:** CodeQL, Trivy container scans, GitHub Advanced Security imports.

Honest positioning — see `docs/enterprise/sales/COMPOSE_NOT_REPLACE.md`.
