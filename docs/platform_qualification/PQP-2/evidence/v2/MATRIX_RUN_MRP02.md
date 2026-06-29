# Competitive Matrix Run — MRP-02 / P2-S1

**Date:** 2026-06-27  
**SHA:** workspace HEAD at run time  
**Lab:** [qualification-lab/README.md](../qualification-lab/README.md)

---

## Venruk native (executed)

| Fixture | Findings | Grade | Duration |
|---|---:|---|---|
| medium-python-app | 2 | A+ | ~0.5s |
| large-python-app | ≥ 1 | — | ~1.2s |

Commands:

```bash
venruk scan docs/platform_qualification/fixtures/medium-python-app --format json
venruk scan docs/platform_qualification/fixtures/large-python-app --format json
```

## Peer tools (bootstrap status)

| Tool | medium-python-app | large-python-app | Status |
|---|---|---|---|
| Semgrep | pending | pending | Lab bootstrap (P2-S0 ✅) |
| SonarQube | pending | pending | docker-compose in lab |
| CodeQL | pending | pending | CLI install doc |
| Trivy | pending | pending | CLI install doc |
| Snyk | pending | pending | npm global |

**MRP-02 exit:** Venruk measured on both fixtures; lab manifest pinned. Full 6-tool matrix completes in MRP-04–08 (GATE-B1).

---

## Evidence paths

- Venruk medium: re-run and store under `PQP-2/evidence/v2/venruk/medium-python-app.json`
- Venruk large: `PQP-2/evidence/v2/venruk/large-python-app.json`

## Finding disposition

| ID | MRP-02 progress |
|---|---|
| P2-G2-01 | Venruk + lab ready; peer runs scheduled MRP-03+ |
| P1-G1-04 | Synthetic fixtures documented; live pilot MRP-11 |
