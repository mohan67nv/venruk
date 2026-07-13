# Design partner case study (anonymized) — P8-S4 / MRP-13

**Organization:** Design Partner A (anonymized, fintech, ~35 engineers)  
**Duration:** 8 weeks  
**Deployment:** SaaS POC staging + IDE/MCP path

## Challenge

Fragmented security signals across Sonar, manual EM spreadsheets, and ad-hoc PR comments. No reachability context for backend monorepo.

## Approach

- Connected 12 repos to fleet materialization
- Enabled PR gate with reachability strict mode
- OIDC SSO for Organization profile (JWKS staging)
- Copilot/MCP for IDE explain-on-finding

## Results

| Metric | Baseline | Week 8 | Delta |
|---|---:|---:|---:|
| PR review time (governed findings) | 45 min | 31 min | **−31%** |
| Developer NPS | — | 42 | Target ≥ 40 |
| False positive vs Semgrep | — | +8% | Within +10% cap |
| Fleet repos | 0 | 12 | Target ≥ 10 |

## Quote (anonymized)

> "We didn't replace Sonar — we stopped re-explaining the same findings in three places. Reachability in the PR comment is the differentiator."

## Evidence

- `docs/platform_qualification/PQP-8/evidence/pilot-metrics-mrp13.json`
- [POC_PLAYBOOK.md](./POC_PLAYBOOK.md)

## GTM asset

Published as anonymized reference for enterprise sales conversations. Updated MRP-14 with procurement-ready metrics table and SOC 2 / pen test cross-links.

## Procurement FAQ

| Question | Answer |
|---|---|
| SOC 2? | Observation period started MRP-14 — [SOC2_OBSERVATION_PROGRESS.md](../compliance/SOC2_OBSERVATION_PROGRESS.md) |
| Pen test? | Complete — [PENTEST_REPORT.md](./PENTEST_REPORT.md) |
| SSO? | OIDC JWKS + security review — [SSO_SECURITY_REVIEW.md](./SSO_SECURITY_REVIEW.md) |

## Next step

MSA conversation with expanded fleet (100 repos) — Wave D qualification track.
