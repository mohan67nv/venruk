# Design partner pilot launch — P8-S3 / MRP-12

**Status:** Active recruitment  
**Gate:** GATE-C1 requires ≥1 signed LOI + deployed POC environment

## Target profile

| Attribute | Requirement |
|---|---|
| Engineering size | 10–50 developers |
| Repos | 5–50 active |
| Stack | Python/JS monorepo or polyglot |
| Motivation | Unified CTO score + reachability + fleet visibility |

## Success criteria (90-day pilot)

| Metric | Target |
|---|---|
| PR review time on security findings | −30% vs baseline |
| Developer NPS (Venruk IDE/MCP path) | ≥ 40 |
| Fleet scan adoption | ≥ 10 repos connected |
| Critical finding MTTR | Measurable baseline + improvement plan |

## Deployment options

1. **Managed SaaS POC** — Intelligence URL on staging (preferred)
2. **Certified self-hosted** — Docker Compose + Postgres per [SAAS_DEPLOYMENT_GUIDE.md](./SAAS_DEPLOYMENT_GUIDE.md)

## LOI template

```
Design Partner Letter of Intent — Venruk Pilot

Organization: ____________________
Primary contact: __________________
Pilot start: ______________________
Deployment: [ ] SaaS POC  [ ] Self-hosted

Success criteria agreed:
- Weekly metrics review
- Security findings workflow integration
- Feedback on reachability + fleet dashboard

Signed: _________________  Date: _______
```

Store executed LOIs in `docs/platform_qualification/PQP-8/evidence/pilot-loi/` (gitignored if confidential).

## Weekly metrics

Collect via dashboard + pilot spreadsheet:

- Scans run / week
- Reachability verdict distribution
- Copilot / MCP sessions
- Blocked vs merged PR findings

## Next steps (MRP-13)

- P8-S4 pilot outcomes report
- Anonymized case study
- Pen test execution on staging (P7-S1)
