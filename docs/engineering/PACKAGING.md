# Venruk packaging — IR S10 / MRP-12

**Status:** Core install remains full-featured for CI; optional extras split advanced bundles.

## Install profiles

| Profile | Command | Includes |
|---|---|---|
| Minimal CLI | `pip install .` | Scanners, workspace, store (current default deps) |
| Dashboard / SaaS | `pip install ".[dashboard]"` | FastAPI, SQLAlchemy, Alembic, Postgres |
| AI | `pip install ".[ai]"` | OpenAI, Anthropic, Ollama |
| SBOM export | `pip install ".[sbom]"` | CycloneDX BOM generator |
| Observability | `pip install ".[observability]"` | OpenTelemetry SDK (GATE-C1 export) |
| Developer | `pip install ".[dev]"` | pytest, ruff, mypy, import-linter |
| Full | `pip install ".[all]"` | All extras |

## Dual dashboard frontend (R-A-L-3)

| Path | Role |
|---|---|
| `web/` | **Source** — React/Vite dashboard development tree |
| `frontend/` | **Built static** — production assets served by `dashboard/server.py` |

Do not edit `frontend/` directly; rebuild from `web/` for UI changes.

## OpenAI constraint (R-A-L-4)

Single constraint: `openai>=2.43.0` in core; `ai` extra matches.

## Deferred (post MRP-12)

Moving FastAPI/SQLAlchemy from core → `[dashboard]` only is tracked for MRP-13 packaging hardening to avoid breaking existing CI installs.
