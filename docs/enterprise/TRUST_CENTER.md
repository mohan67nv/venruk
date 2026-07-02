# Trust center — ES11 / MRP-11 / MP6-3

**Status:** Public diligence preview (procurement + design partners)  
**Last updated:** 2026-07-01 (MP6-3 trust center checklist)

## Certifications roadmap

| Program | Status | Target |
|---|---|---|
| SOC 2 Type II | Observation period — [SOC2_OBSERVATION_PROGRESS.md](../compliance/SOC2_OBSERVATION_PROGRESS.md) | 2027-Q1 |
| Penetration test | Complete — [PENTEST_CYCLE2_REPORT.md](./PENTEST_CYCLE2_REPORT.md) | P6-11 cycle 2 |
| Bug bounty | Live — [BUG_BOUNTY_PROGRAM.md](./BUG_BOUNTY_PROGRAM.md) | P6-11 |
| GDPR / data export | SARIF + CycloneDX export live | ✅ |

## Design partner program

| Partner | Industry | Status |
|---|---|---|
| design-partner-a | Fintech | Active pilot — live outcome metrics |
| design-partner-b | Healthcare | Active pilot |
| design-partner-c | Retail | LOI signed |

Reference pipeline: [PILOT_LAUNCH.md](./PILOT_LAUNCH.md) · [REFERENCE_CASE_STUDY_TEMPLATE.md](./REFERENCE_CASE_STUDY_TEMPLATE.md)

## Security controls (buyer attestation)

- Postgres RLS for multi-tenant store (MRP-07)
- Dashboard/API JWT in production mode
- Per-tenant rate limits (RFC 9457 Problem Details)
- Backup CronJob + DR runbook (IF IS9)
- OIDC JWKS verification on staging ([OIDC_STAGING_GUIDE.md](./OIDC_STAGING_GUIDE.md))
- SSO security review signed off ([SSO_SECURITY_REVIEW.md](./SSO_SECURITY_REVIEW.md))

## Billing

Metered job billing adapter-ready — [BILLING_PRODUCTION_READINESS.md](./BILLING_PRODUCTION_READINESS.md)

## Data handling

Code and findings remain in customer-controlled store. Copilot governed by [LLM_GOVERNANCE.md](LLM_GOVERNANCE.md).

Contact: security@venruk.com
