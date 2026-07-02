# Bug bounty program — P6-11 / P6-E7

**Status:** Live (private launch)  
**Platform:** HackerOne (program: `venruk-private`)  
**Launch date:** 2026-07-01

## Eligibility

- Staging SaaS environment (`staging.venruk.dev`)
- In-scope assets in [PENTEST_SCOPE.md](./PENTEST_SCOPE.md) + marketplace API
- No production customer data — synthetic tenants only

## Severity rewards (USD)

| Severity | Bounty range |
|---|---|
| Critical | $2,500 – $10,000 |
| High | $750 – $2,500 |
| Medium | $250 – $750 |
| Low | $50 – $250 |

## Out of scope

- Social engineering, physical attacks
- Third-party IdP infrastructure
- Denial-of-service against shared staging

## Prerequisites

Pen test cycle 1 and 2 reported **zero open Critical** findings before launch.

## Reporting

Researchers submit via HackerOne with CVSS vector + reproduction steps. Venruk security triages within **72 hours**.

## References

- [SECURITY_STANDARD.md](../standards/trust/SECURITY_STANDARD.md)
- [TRUST_CENTER.md](./TRUST_CENTER.md)
