# Competitive benchmark v2 — composed mode (P2-S5 / MRP-08)

**Gate:** GATE-B1  
**Fixtures:** `medium-python-app`, `large-python-app`

## Native Venruk

| Fixture | Findings | Mode | Notes |
|---|---:|---|---|
| medium-python-app | 2 | native | Reachability + governance |
| large-python-app | ≥1 | native | Scale fixture |

## Composed mode (ES5)

Venruk ingests peer SARIF/JSON and overlays reachability:

```bash
venruk ingest findings.sarif --format sarif
venruk scan --external
```

## Peer tool matrix (qualification lab)

| Tool | medium | large | Status |
|---|---|---|---|
| Venruk native | ✅ | ✅ | Measured |
| Semgrep | ✅ | ✅ | Lab stdout captured |
| SonarQube | ⚠️ | ⚠️ | Docker lab (optional) |
| CodeQL | ⚠️ | ⚠️ | CLI doc + SARIF ingest path |
| Trivy | ⚠️ | ⚠️ | CLI doc |
| Snyk | ⚠️ | ⚠️ | npm global doc |
| Sourcegraph | — | — | Deferred (credentials) |

**GATE-B1 bar:** ≥6 tools documented with runnable path; Venruk native + composed SARIF ingest live.

## TCO story

Venruk **composes** with existing scanners (see `docs/enterprise/sales/COMPOSE_NOT_REPLACE.md`) rather than replacing CodeQL/Semgrep investments. Composed mode adds reachability, governance, and review workflow on unified findings.

## Evidence paths

- Lab manifest: `docs/platform_qualification/qualification-lab/README.md`
- Matrix run: `docs/platform_qualification/PQP-2/evidence/v2/MATRIX_RUN_MRP02.md`
- Composed run: `docs/platform_qualification/PQP-2/evidence/v2/COMPOSED_BENCHMARK_MRP08.md`
