# PQP Repository Matrix

**Status:** Initialized — no repositories selected  
**Last updated:** 2026-06-27  
**Owner:** PQP-1

---

## Purpose

Register every repository used for platform qualification. All PQP-2, PQP-3, PQP-5 benchmarks must use repositories from this matrix for comparability.

---

## Repository Tiers

| Tier | Target Size | File Count | Languages | Status |
|---|---|---|---|---|
| Small | < 10K LOC | TBD | TBD | Not selected |
| Medium | 10K–100K LOC | TBD | TBD | Not selected |
| Large | 100K–500K LOC | TBD | TBD | Not selected |
| Monorepo | Multi-package | TBD | Mixed | Not selected |
| Enterprise | Private / regulated | TBD | TBD | Not selected |

---

## Repository Registry

| ID | Name | Tier | Language(s) | Type | LOC (est.) | Selected | Qualified | Notes |
|---|---|---|---|---|---:|---|---|---|
| — | *Pending selection* | — | — | — | — | No | Pending | Populate in PQP-1 |

---

## Selection Criteria

| Criterion | Requirement |
|---|---|
| Small | Single package, < 10K LOC, Python or JS primary |
| Medium | Production-style app, 10K–100K LOC |
| Large | Real open-source or internal mirror, 100K+ LOC |
| Monorepo | ≥3 packages, shared CI, mixed languages |
| Enterprise | Optional NDA repo; regulated-industry patterns |

---

## Usage by PQP

| PQP | Repositories Required |
|---|---|
| PQP-1 | All tiers (minimum 1 per tier) |
| PQP-2 | Same fixture as PQP-1 medium repo |
| PQP-3 | Small + medium |
| PQP-5 | All tiers + monorepo |

---

## Qualification Record Template

When a repository is qualified, add:

```
Qualified: YES/NO
Scan ID: <scan_id>
Date: YYYY-MM-DD
Findings count: N
RC1 issues: 0
Evidence: PQP-1/evidence/<repo-id>/
```

---

## References

- [PQP-1/EXECUTION.md](./PQP-1/EXECUTION.md)
- [PQP_EVIDENCE_MATRIX.md](./PQP_EVIDENCE_MATRIX.md) — E1-* rows
