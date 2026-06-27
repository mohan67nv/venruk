# PQP Repository Matrix

**Status:** Populated — PQP-1 complete  
**Last updated:** 2026-06-27  
**Owner:** PQP-1

---

## Purpose

Register every repository used for platform qualification. All PQP-2, PQP-3, PQP-5 benchmarks must use repositories from this matrix for comparability.

---

## Repository Tiers

| Tier | Target Size | File Count | Languages | Status |
|---|---|---|---|---|
| Small | < 10K LOC | 2 | Python | ✅ Qualified |
| Medium | 10K–100K LOC | 120 | Python | ✅ Qualified |
| Large | 100K–500K LOC | 500 | Python | ✅ Qualified |
| Monorepo | Multi-package | 3 packages | Python | ✅ Qualified |
| Enterprise | Private / regulated | — | — | Not selected |

---

## Repository Registry

| ID | Name | Tier | Language(s) | Type | LOC (est.) | Selected | Qualified | Notes |
|---|---|---|---|---|---:|---|---|---|
| R-001 | small-python-app | Small | Python | Synthetic fixture | ~50 | Yes | Yes | Seeded vulns: eval, hardcoded password |
| R-002 | medium-python-app | Medium | Python | Synthetic fixture | ~2,400 | Yes | Yes | 120 modules, token patterns |
| R-003 | large-python-app | Large | Python | Synthetic fixture | ~10,000 | Yes | Yes | 500 modules, os.environ patterns |
| R-004 | monorepo-mixed | Monorepo | Python | Synthetic fixture | ~200 | Yes | Yes | 3 packages: api, worker, shared |
| R-005 | fleet-10 | Multi-repo | Python | Synthetic fleet | ~50×10 | Yes | Yes | 10 repos under `fixtures/fleet/` |

**Fixture root:** `docs/platform_qualification/fixtures/`

---

## Qualification Record

### R-001 small-python-app

```
Qualified: YES
Scan ID: 23251b57
Date: 2026-06-27
Findings count: 6
RC1 issues: 0
Evidence: PQP-1/evidence/small-repo/
```

### R-002 medium-python-app

```
Qualified: YES
Scan ID: 5bdc9808
Date: 2026-06-27
Findings count: 2
RC1 issues: 0
Evidence: PQP-1/evidence/medium-repo/
```

### R-003 large-python-app

```
Qualified: YES
Scan ID: 5214e17b
Date: 2026-06-27
Findings count: 0
RC1 issues: 0
Evidence: PQP-1/evidence/large-repo/
Note: V1 — zero findings on seeded patterns
```

### R-004 monorepo-mixed

```
Qualified: YES
Scan ID: dc1cedc5
Date: 2026-06-27
Findings count: 6
RC1 issues: 0
Evidence: PQP-1/evidence/monorepo/
```

### R-005 fleet-10

```
Qualified: YES
Scan IDs: 10 (see fleet-summary.json)
Date: 2026-06-27
Findings count: 2 per repo
RC1 issues: 0
Evidence: PQP-1/evidence/multi-repo/
```

---

## Usage by PQP

| PQP | Repositories Required | Repositories Used |
|---|---|---|
| PQP-1 | All tiers | R-001 through R-005 ✅ |
| PQP-2 | Same fixture as PQP-1 medium | R-002 |
| PQP-3 | Small + medium | R-001, R-002 |
| PQP-5 | All tiers + monorepo | R-001 through R-004, R-005 |

---

## References

- [PQP-1/COMPLETION_REPORT.md](./PQP-1/COMPLETION_REPORT.md)
- [PQP_EVIDENCE_MATRIX.md](./PQP_EVIDENCE_MATRIX.md) — E1-* rows
