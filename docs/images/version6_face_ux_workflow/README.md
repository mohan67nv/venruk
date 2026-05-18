# Version 6 — Face UX Workflow Architecture

**Date:** 2026-06-29  
**Authority:** [MASTER_VENRUK_NEXTGEN_PLAN.md](../../architecture/05-face(B)/MASTER_VENRUK_NEXTGEN_PLAN.md) · [VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md](../../architecture/05-face(B)/VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md)  
**Scope:** Face web console entry · sidebar modes · profile/density · widget batch maturity · future auth

## Reading order

| Step | File | What you learn |
|------|------|----------------|
| 1 | `01-face-ux-entry-and-session.mmd` | How users enter the dashboard today (no login) |
| 2 | `02-face-ux-data-pipeline.mmd` | Scan → projection → composition → React widgets |
| 3 | `03-face-sidebar-modes-and-batches.mmd` | 9 sidebar modes vs widget batch delivery (A–D) |
| 4 | `04-face-profile-density-flow.mmd` | Profile redaction + density limits + URL/localStorage |
| 5 | `05-face-shell-layout.mmd` | Fixed sidebar, sticky header, auto-hide on scroll |
| 6 | `06-face-future-auth-and-tiers.mmd` | Foundation login + 2031 tier gate (planned) |

## Sprint alignment

| Diagram | Face sprint |
|---------|-------------|
| 01–02 | S1 shell + S3 projection |
| 03 | S5 Batch A (Engineering + Security) · S6 persona gates · S7 Batch B |
| 04 | S5 developer persona · S6 executive/security |
| 05 | S5 UX polish |
| 06 | FND3 auth · Y31 tier gate |

## Render SVG

```bash
cd docs/images/version6_face_ux_workflow/
PUPPETEER_EXECUTABLE_PATH="$(find $TMPDIR -name chrome-headless-shell -type f 2>/dev/null | head -1)" \
  mmdc -p ../version1_tier1_nervous_system_wiring/puppeteer-config.json -i 01-face-ux-entry-and-session.mmd -o 01-face-ux-entry-and-session.svg
```

Or use [Mermaid Live Editor](https://mermaid.live).
