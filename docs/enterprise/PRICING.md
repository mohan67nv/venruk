# Venruk pricing — P8-S2 / ES11 / MRP-11

**Status:** Public preview (docs); website TBD

| Tier | Profile | Includes | Indicative |
|---|---|---|---|
| **Team** | `team` | Single org, dashboard, VS Code, MCP, fleet ≤10 repos | Contact sales |
| **Organization** | `organization` | Fleet 100+, job queue, SSO-ready SaaS POC, JetBrains beta | Contact sales |
| **Enterprise** | `enterprise` | Postgres RLS, air-gapped, audit export, custom SLA | Contact sales |

## Compose positioning

Venruk **composes** with CodeQL, Trivy, and GitHub Advanced Security — we do not claim to replace Snyk or Sonar in their core lanes. See [benchmarks](benchmarks/SCANNER_COMPARISON.md) and [product assessment](../vision/VENRUK_PRODUCT_ASSESSMENT_2026-07.md).

## Export guarantees

- SARIF import/export
- CycloneDX SBOM via `venruk sbom export`
- Policy verdict JSON for CI gates
