# P-00 GA Packaging Policy

**Status:** DRAFT (Sprint P-00)  
**Owner:** Release Engineering  
**Last updated:** 2026-07-14  
**Implements:** Gap G-10

---

## Current state

| Field | Value |
|-------|-------|
| Package | `venruk` |
| Version | `0.2.0` |
| PyPI classifier | `Development Status :: 3 - Alpha` |
| Install | `pip install venruk` / `uv pip install -e ".[dev]"` |

---

## Target state (GA — Sprint P-10)

| Field | Value |
|-------|-------|
| Version | `1.0.0` |
| PyPI classifier | `Development Status :: 5 - Production/Stable` |
| Python | `>=3.12` (unchanged) |
| Changelog | `CHANGELOG.md` with semver sections |
| Artifacts | PyPI wheel + sdist; optional air-gap bundle |

---

## Version policy

- **0.x** — Pre-GA; API may change with migration notes
- **1.0.0** — GA; semver strictly enforced
- **Patch** — bugfix, no API break
- **Minor** — backward-compatible features (post-GA program only)
- **Major** — breaking changes (rare; major release playbook)

---

## Extras (unchanged at GA)

| Extra | Purpose |
|-------|---------|
| `dev` | pytest, ruff, mypy |
| `dashboard` | FastAPI, SQLAlchemy, Postgres |
| `ai` | LLM providers |
| `observability` | OpenTelemetry |
| `all` | Full install |

See `docs/engineering/PACKAGING.md` for profiles.

---

## GA release checklist (packaging)

- [ ] `pyproject.toml` classifier → Production/Stable
- [ ] Version bump to `1.0.0`
- [ ] `CHANGELOG.md` GA section complete
- [ ] README install instructions match PyPI
- [ ] Trust center claims match cert state (no over-claim)
- [ ] Air-gap bundle script + signature verify (P-07/P-10)
- [ ] `production-release.yml` evidence JSON attached

---

## Sprint P-00 deliverable

This policy document only. **No version or classifier change until P-10.**

---

END
