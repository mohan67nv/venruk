# Scanner Registry Expansion Plan — Phase 5

**Status:** Approved (Sprint P5-1)  
**Epic:** P5-E1  
**Registry:** `pyproject.toml` → `[project.entry-points."venruk.plugins"]`

---

## Current registry (frozen names)

| Plugin key | Module | Phase 5 action |
|---|---|---|
| `secrets` | `venruk.scanners.secrets` | Enhance patterns |
| `quality` | `venruk.scanners.quality` | Extend language support |
| `sast` | `venruk.scanners.sast` | **Rule pack v2 expansion** |
| `dependencies` | `venruk.scanners.dependencies` | SBOM input enrichment |
| `architecture` | `venruk.scanners.architecture` | No change |
| `config_audit` | `venruk.scanners.config_audit` | Extend patterns |
| `docker` | `venruk.scanners.docker.scanner` | Harden rules |
| `kubernetes` | `venruk.scanners.kubernetes.scanner` | Harden rules |
| `terraform` | `venruk.scanners.iac.scanner` | Harden rules |
| `external` | `venruk.scanners.external.plugin` | Document for marketplace prep |

---

## Planned additions (Phase 5)

| Plugin key | Module | Sprint | Notes |
|---|---|---|---|
| `sbom` | `venruk.sbom.scanner` | P5-2 | Reads store artifacts; export-only initially |
| `helm` | `venruk.scanners.helm.scanner` | P5-3 | Optional; wraps K8s patterns |
| `github_actions` | `venruk.scanners.ci.github_actions` | P5-3 | Workflow security patterns |

**No new keys without ADR amendment** if they require Gen1 changes.

---

## Registration rules

1. Every scanner implements `ScannerPlugin` protocol (`plugins/base.py`)
2. Scanners write findings to `ScanResult` only — persistence via orchestrator
3. Plugin metadata includes: `supported_languages`, `estimated_cost`, `rule_count`
4. `DeploymentProfile` may disable plugins per profile (Team+ enables all)

---

## pyproject.toml change process

1. RFC approval (this document)
2. Unit tests for plugin load
3. Integration test: scan → store → load
4. Update [LANGUAGE_COVERAGE_MATRIX.md](LANGUAGE_COVERAGE_MATRIX.md)
5. Update BUILD_STATUS_GAP_MATRIX

---

## F7 alignment (scanner name consistency)

| Legacy alias | Canonical key | Action |
|---|---|---|
| `k8s` | `kubernetes` | Document alias in CLI only |
| `iac` | `terraform` | Document alias in CLI only |

---

## Exit criteria (P5-2)

- [ ] `sbom` plugin registered (stub acceptable)
- [ ] Rule pack v2 directory scaffolded
- [ ] Plugin load test covers all entry points
- [ ] No duplicate scanner logic outside `scanners/`
