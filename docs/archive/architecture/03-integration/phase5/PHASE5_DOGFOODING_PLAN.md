# Phase 5 Internal Dogfooding Plan

**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](PHASE5_ARCH_BLUEPRINT.md)  
**Validation:** [PHASE5_VALIDATION_PLAN.md](../../../validation/PHASE5_VALIDATION_PLAN.md)

---

## Purpose

Venruk validates Phase 5 continuously on **itself** before customer pilots. This is the mandatory continuous validation loop.

---

## Dogfooding loop

```
venruk scan .
        │
        ▼
IntelligenceStore (.venruk/store/)
        │
        ├──► GitHub App (venruk org repo PRs)
        │         │
        │         ▼
        │    Check Run + PR review
        │
        ├──► Dashboard (localhost + staging SaaS)
        │         │
        │         ▼
        │    Fleet · trends · copilot chat
        │
        ├──► Learning snapshot (cron / workflow)
        │         │
        │         ▼
        │    Gen3 trends → dashboard
        │
        ├──► Copilot (CLI + MCP + dashboard)
        │         │
        │         ▼
        │    Explain findings on real Venruk code
        │
        ├──► IDE (Cursor/VS Code via MCP)
        │         │
        │         ▼
        │    Inline explain on src/venruk/
        │
        ├──► Runtime bridge (staging webhooks)
        │         │
        │         ▼
        │    Mock Datadog/Sentry → correlate
        │
        └──► Outcome feedback (W-E4)
                  │
                  ▼
             Gen3 outcome → recommendation propose
```

---

## Sprint activation schedule

| Sprint | Dogfood focus | Exit signal |
|---|---|---|
| P5-1 | Harness on self-repo small path | Baseline timings recorded |
| P5-2 | SBOM export on Venruk deps | Valid CycloneDX in CI artifact |
| P5-3 | Runtime mock webhooks | Correlation on real finding |
| P5-5 | PR review on internal PRs | Evidence citations in comments |
| P5-6 | GitHub App on Venruk repo | Check Run without local CLI |
| P5-8 | Dashboard v2 daily use | Team uses dashboard not CLI for triage |
| P5-9 | MCP in Cursor daily | Engineers use MCP explain weekly |
| P5-12 | Full loop demo | Incident → finding → copilot → Jira |

---

## Environments

| Environment | Profile | Purpose |
|---|---|---|
| Local dev | Solo | Fast iteration |
| CI (GitHub Actions) | Team | SLA harness + scan gate |
| Staging SaaS | Organization | App + dashboard + RBAC |
| Production SaaS | Enterprise | Pilot customers only (post P5-11) |

---

## Metrics tracked

| Metric | Source | Review cadence |
|---|---|---|
| Scan duration (self) | SLA harness | Every PR |
| Check Run duration | GitHub API | Weekly |
| Dashboard load time | RUM / manual | Weekly |
| Copilot citation rate | CopilotExecution audit | Weekly |
| False positive rate (internal) | Engineer survey | Sprint retro |

---

## Ownership

| Role | Responsibility |
|---|---|
| Platform lead | Harness + CI green |
| Integrations lead | GitHub App dogfood |
| Frontend lead | Dashboard daily use |
| Security lead | Pen test findings on dogfood paths |
| All engineers | ≥1 MCP explain session / sprint (P5-9+) |

---

## Non-negotiables

1. Never dogfood against legacy cache — store only
2. Never skip orchestrator in App path
3. File gap audit item for every dogfood failure
4. Update BUILD_STATUS_GAP_MATRIX after each sprint
