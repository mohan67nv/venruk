# Trust center — ES11 / MRP-11

**Status:** Internal preview (procurement diligence)

## Certifications roadmap

| Program | Status | Target |
|---|---|---|
| SOC 2 Type II | Observation period kickoff | MRP-14 |
| Penetration test | Scheduled — [PENTEST_SCOPE.md](./PENTEST_SCOPE.md) | MRP-13 execution |
| GDPR / data export | SARIF + CycloneDX export live | ✅ |

## Security controls (buyer attestation)

- Postgres RLS for multi-tenant store (MRP-07)
- Dashboard/API JWT in production mode
- Per-tenant rate limits (RFC 9457 Problem Details)
- Backup CronJob + DR runbook (IF IS9)
- OIDC JWKS verification on staging ([OIDC_STAGING_GUIDE.md](./OIDC_STAGING_GUIDE.md))

## Data handling

Code and findings remain in customer-controlled store. Copilot governed by [LLM_GOVERNANCE.md](LLM_GOVERNANCE.md).

Contact: security@venruk.com (placeholder for design partners)
