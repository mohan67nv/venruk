# 2031 procurement demo script (P6-13 / P6-E9)

**Audience:** Internal procurement + F500 champion demos  
**Tiers:** Business + Enterprise  
**Duration:** ~45 minutes

## Prerequisites

- Dashboard running: `venruk dashboard serve`
- Business tier header: `X-Venruk-Tier: business`
- Enterprise tier header: `X-Venruk-Tier: enterprise`
- Optional watch terminal: `venruk watch .`

## Scenario 1 — Adaptive composition (Business)

**Goal:** Show adaptive workspace under 500ms p95.

1. Open engineering mode.
2. `GET /api/composition/metrics` — confirm p95 below SLO.
3. Switch persona query via `GET /v1/api/workspace/intent?query=show critical findings`.

**Talk track:** Replaces static dashboard tiles with tier-aware adaptive layout.

## Scenario 2 — Live patch stream (Business)

**Goal:** Demonstrate 5s patch SLO under file changes.

1. Start SSE: `GET /v1/api/workspace/events/patches`
2. Edit a tracked file; observe patch event latency.
3. Reference P6-11 soak evidence (`p6-11-watch-soak.json`).

## Scenario 3 — Engineering memory (Enterprise)

**Goal:** Memory recall enriches governed findings.

1. `GET /v1/api/memory/recall` with finding fingerprint (Enterprise header).
2. Show category pattern summary when no exact fingerprint match.
3. Note pgvector backend when `DATABASE_URL` configured (P6-12).

## Scenario 4 — Threat intelligence (Enterprise)

**Goal:** CVE → alert under 60s.

1. `GET /v1/api/threat/alerts` with Enterprise tier.
2. Reference threat SLO soak (`p6-11-threat-intel-soak.json`).

## Scenario 5 — Marketplace trust (Enterprise)

**Goal:** Signed connectors + revocation drill.

1. `GET /api/marketplace/connectors` — certified Slack/Jira/etc.
2. Admin revoke compromised plugin: `POST /api/marketplace/connectors/{id}/revoke`
3. Confirm enable blocked and auto-disable of active installs.

## Verification helper

```python
from venruk.platform.procurement_demo import verify_procurement_demo_readiness
verify_procurement_demo_readiness(project_root=".")
```

## Exit criteria

All five scenarios pass on staging with Business + Enterprise headers. Evidence: `p6-13-persona-matrix-staging.json`.

## References

- [P6-13_EVIDENCE.md](../architecture/03-integration/phase6/P6-13_EVIDENCE.md)
- [SUPPORT_24X7_RUNBOOK.md](./SUPPORT_24X7_RUNBOOK.md)
