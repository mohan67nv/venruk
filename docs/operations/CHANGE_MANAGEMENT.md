# Change management (P6-10 / SOC2 CC8.1)

**Owner:** Engineering lead  
**Production deploy path:** `.github/workflows/production-release.yml`

## Policy

All production releases require:

1. Green CI on `dev` branch (`venruk-check.yml`)
2. Manual `workflow_dispatch` of `production-release.yml`
3. **GitHub Environment approval** (`production` environment with required reviewers)
4. Full regression gate from `scripts/ci/test-gate-paths.txt`
5. **Post-Phase-6 maintenance gate** — `scripts/ci/run-post-phase6-maintenance.sh` (MP6-1…MP6-4)

## Approval workflow

| Step | Actor | Evidence |
|---|---|---|
| PR merge to `dev` | Author + reviewer | GitHub PR approval |
| CI gate pass | GitHub Actions | `venruk-check` workflow run |
| Production release | Release manager | `production-release` workflow + environment approval |
| Post-deploy verify | On-call | platform-health + `/health/ready` |

## Rollback

1. Re-run previous release tag via `workflow_dispatch` with prior SHA input
2. Confirm platform-health availability restored
3. Document rollback in incident record if customer-impacting

## References

- [RELEASE_STANDARD.md](../standards/operations/RELEASE_STANDARD.md)
- [SOC2_READINESS.md](../compliance/SOC2_READINESS.md)
