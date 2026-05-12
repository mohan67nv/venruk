# Version 5 — Face Redemption Architecture Diagrams

**Date:** 2026-06-28  
**Authority:** [MASTER_VENRUK_FACE_REDEMPTION_PLAN.md](../../architecture/05-face/MASTER_VENRUK_FACE_REDEMPTION_PLAN.md)

## View in browser (recommended)

```bash
xdg-open docs/images/version5_face_redemption/01-full-stack-architecture-viewer.html
```

**v3 viewer:** sidebar navigation · lazy render per tab · zoom/pan · full-stack workflow on tab ③.

## Reading order

| Step | File | What you learn |
|------|------|----------------|
| 1 | `01a-product-dataflow-simple.mmd` | 8-step core spine (left→right) |
| 2 | `01c-platform-to-surface-map.mmd` | 3 columns: Platform · Face · Surfaces |
| 3 | `01-full-stack-architectural-workflow-v2.mmd` | **Complete** v4 + Face + Foundation + 2031 stack |
| 4 | `01b-user-journeys.mmd` | Who → moment → surface → contract |
| 5 | `02-venruk-face-low-level-architecture.mmd` | Face-only detail |
| 6 | `03-face-redemption-gap-matrix.mmd` | Maturity colors |

## Files

| File | Purpose |
|------|---------|
| **[01-full-stack-architecture-viewer.html](./01-full-stack-architecture-viewer.html)** | Interactive v3 viewer |
| [01a-product-dataflow-simple.mmd](./01a-product-dataflow-simple.mmd) | Core 8-step spine |
| [01c-platform-to-surface-map.mmd](./01c-platform-to-surface-map.mmd) | Platform → Face → Surfaces |
| [01-full-stack-architectural-workflow-v2.mmd](./01-full-stack-architectural-workflow-v2.mmd) | **Canonical** full-stack workflow (v5.1) |
| [01-full-stack-architectural-workflow.mmd](./01-full-stack-architectural-workflow.mmd) | Same content as v2 (alias for tooling) |
| [01b-user-journeys.mmd](./01b-user-journeys.mmd) | User journey columns |
| [02-venruk-face-low-level-architecture.mmd](./02-venruk-face-low-level-architecture.mmd) | Face pipeline detail |
| [03-face-redemption-gap-matrix.mmd](./03-face-redemption-gap-matrix.mmd) | Gap matrix |

## How to read the full-stack workflow (v2)

Top-to-bottom flowchart merging **version4_gen4_freeze** with Face Redemption:

- **Users & surfaces** — CLI, API, MCP, Engineering Workspace, PR/MR, TUI, exports
- **Face layer** — FaceService, ScanReport, ViewDTO, static/adaptive composition, VDS, 65 widgets, TierFeatureGate, DiffEngine
- **Orchestration & write** — IRO, scan path, Intelligence Store, PostgreSQL RLS, audit
- **Trust** — RBAC, signed bundles, encryption, tenant isolation, GDPR, AI decision record
- **Gen1–Gen4** — separate frozen subgraphs (same detail level as v4 diagram)
- **Enterprise** — policy, compliance, fleet
- **Gen5 / SaaS** — deferred product surface + Phase 4 control plane
- **Foundation / 2031 / Wave B** — post-F12 foundation, ten 2031 capabilities, deferred parity (dotted)

**Solid arrows** = active wiring. **Dotted** = trust cross-cuts or deferred post–Face RC work.

## Gap matrix colors

| Color | Meaning |
|-------|---------|
| Green `#d4edda` | Done / frozen |
| Yellow `#fff3cd` | Partial |
| Blue `#cce5ff` | Planned sprint |
| Red `#f8d7da` | Deferred after Face RC |

## Render SVG locally

```bash
cd docs/images/version5_face_redemption
npx -y @mermaid-js/mermaid-cli@10 -i 01a-product-dataflow-simple.mmd -o 01a.svg -w 2400
npx -y @mermaid-js/mermaid-cli@10 -i 01c-platform-to-surface-map.mmd -o 01c.svg -w 2000
npx -y @mermaid-js/mermaid-cli@10 -i 01-full-stack-architectural-workflow-v2.mmd -o 01-v2.svg -w 3200 -H 2400
```
