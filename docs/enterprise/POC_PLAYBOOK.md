# 90-day POC playbook — ES12 / MRP-13

**Audience:** Sales, CS, platform team  
**Profile:** Team+ → Organization pilot (10–50 developers)

## Structure

| Phase | Weeks | Goal |
|---|---|---|
| Kickoff | 1 | Deploy POC, SSO, 3–5 repos connected |
| Adoption | 2–4 | IDE/MCP + PR gate workflow live |
| Expansion | 5–8 | Fleet 10+ repos, EM dashboard review |
| Decision | 9–12 | Metrics review, MSA or exit |

## Team selection

- 2–3 squads (backend-heavy preferred)
- 1 executive sponsor (CTO/VP Eng)
- 1 security champion

## Success metrics

| Metric | Target | Source |
|---|---|---|
| PR review fatigue on governed findings | −30% | GitHub/GitLab analytics |
| Developer NPS (explain/impact) | ≥ 40 | [SURVEY_PROTOCOL.md](../platform_qualification/PQP-3/evidence/SURVEY_PROTOCOL.md) |
| False positives vs Semgrep baseline | ≤ +10% | Competitive lab |
| Fleet repos connected | ≥ 10 | Fleet dashboard |
| Day-30 governance value | Signal required | EM weekly review |

## Day-30 kill switch

If no measurable signal by day 30 (zero PR gate adoption OR NPS < 20), pause expansion and revisit scope with sponsor.

## Deployment checklist

1. Provision tenant (`SaaSControlPlane.provision`)
2. Configure OIDC ([OIDC_STAGING_GUIDE.md](./OIDC_STAGING_GUIDE.md))
3. Enable `VENRUK_SSO_ENFORCE=1` for Organization profile
4. Connect IDE/MCP ([IDE_MCP_GOLDEN_PATH.md](../platform_qualification/IDE_MCP_GOLDEN_PATH.md))
5. Weekly metrics export ([pilot-metrics schema](../platform_qualification/PQP-8/evidence/pilot-metrics-mrp13.json))

## Honest expectations

- **DORA metrics** are proxy estimates — see [LEARNING_COLD_START.md](./LEARNING_COLD_START.md)
- **Learning recommendations** need ~30 scans before meaningful trends
- Venruk **composes** with CodeQL/Sonar — see [COMPOSE_NOT_REPLACE.md](./sales/COMPOSE_NOT_REPLACE.md)

## Artifacts in POC kit

| Document | Purpose |
|---|---|
| [POC_PLAYBOOK.md](./POC_PLAYBOOK.md) | This playbook |
| [PILOT_LAUNCH.md](./PILOT_LAUNCH.md) | LOI + recruitment |
| [TOOL_CONSOLIDATION_ROI.md](./TOOL_CONSOLIDATION_ROI.md) | ROI worksheet |
| [LEARNING_COLD_START.md](./LEARNING_COLD_START.md) | Learning timeline |
| [PRICING.md](./PRICING.md) | Tier alignment |
