# Competitive Qualification Lab (P2-S0 / MRP-01)

Bootstrap environment for running Venruk against peer SAST/SCA tools on shared PQP-1 fixtures.

## Purpose

Close **P2-G2-01** (6/7 competitors not runnable) by pinning tool versions and documenting reproducible runs.

## Fixtures (pinned SHA)

| Fixture | Path | Notes |
|---|---|---|
| medium-python-app | `../fixtures/medium-python-app` | Baseline parity corpus |
| large-python-app | `../fixtures/large-python-app` | Includes `seed_vulnerabilities.py` (MRP-01) |

Record git SHA when executing matrix runs: `git rev-parse --short HEAD`.

## Tools

| Tool | Version pin | Install | Status |
|---|---|---|---|
| Venruk | workspace | `uv pip install -e ".[dev]"` | ✅ Ready |
| Semgrep | 1.x | `pip install semgrep` | 🟡 Bootstrap |
| SonarQube Scanner | 6.x | See `docker-compose.yml` | 🟡 Bootstrap |
| CodeQL CLI | 2.x | GitHub releases | 🟡 Bootstrap |
| Trivy | 0.x | `curl -sfL … \| sh` | 🟡 Bootstrap |
| Snyk CLI | latest | `npm i -g snyk` | 🟡 Bootstrap |
| CodeRabbit | SaaS | API key required | 🔴 P2-S4 |
| Sourcegraph | SaaS | API key required | 🔴 P2-S4 |

See [manifest.json](./manifest.json) for exact version targets.

## Quick start

```bash
# From repo root
docker compose -f docs/platform_qualification/qualification-lab/docker-compose.yml up -d

# Venruk baseline on medium fixture
venruk scan docs/platform_qualification/fixtures/medium-python-app --format json

# Semgrep (after install)
semgrep scan --config auto docs/platform_qualification/fixtures/medium-python-app
```

## Evidence output

Store run artifacts under `docs/platform_qualification/PQP-2/evidence/v2/<tool>/`.

## Wave A exit

MRP-01: lab documented and bootstrap scripts present.  
GATE-B1: ≥6 tools measured on ≥2 fixtures (MRP-08).
