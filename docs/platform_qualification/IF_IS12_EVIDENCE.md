# IF IS12 — Security hardening evidence (MRP-12)

**Epic:** IF-E12  
**Date:** 2026-07-01

## Controls implemented

| Finding | Fix | File |
|---|---|---|
| IF-V1-6 XOR encryption in prod | `VENRUK_PRODUCTION=1` blocks dev XOR; `KmsProvider` protocol | `trust/encryption.py` |
| IF-SG-5 Plugin trust | `VENRUK_PLUGIN_TRUST_MODE=enterprise` + allowlist + hash pins | `plugins/loader.py` |
| IF-L-6 SBOM retention | 90-day retention + 50MB export cap | `sbom/export.py` |
| IF-L-2 Container scan | Trivy job in `.github/workflows/venruk-check.yml` | CI |

## Configuration

| Variable | Values |
|---|---|
| `VENRUK_PRODUCTION` | `1` — disable XOR encryption |
| `VENRUK_PLUGIN_TRUST_MODE` | `open` (default) \| `enterprise` |
| `VENRUK_PLUGIN_ALLOWLIST` | Comma-separated entry point names |
| `VENRUK_PLUGIN_HASH_PINS` | `name=sha256hex,...` |

## Tests

`tests/unit/platform/test_security_hardening_mrp12.py`

## Target score

Team+ single-region readiness: **≥ 75/100** (infra gate for GATE-C1)

Full enterprise multi-tenant **≥ 85/100** remains MRP-13+ with pen test execution and SSO production hardening.
