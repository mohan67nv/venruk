# Venruk vs Snyk — dependency intelligence (honest comparison)

**MRP-10 / ENT ES6 — ENT-SC-6**

| Dimension | Venruk | Snyk |
|---|---|---|
| Advisory sources | OSV + GitHub Advisory enricher (`advisory_enricher.py`) | Proprietary + OSV |
| Reachability | Workspace graph + reasoning layer (Team+) | Snyk Open Source |
| SBOM export | CycloneDX via `venruk.sbom` | ✅ |
| Container scan | **Compose** with Trivy (see below) | Native |
| License policy | SBOM license engine | ✅ |

**Positioning:** Venruk is not a Snyk replacement for dependency-only teams. We win when buyers need **unified SAST + secrets + SBOM + policy + fleet** with honest compose paths.

See `docs/enterprise/compose-with-trivy.md` for container/registry story.
