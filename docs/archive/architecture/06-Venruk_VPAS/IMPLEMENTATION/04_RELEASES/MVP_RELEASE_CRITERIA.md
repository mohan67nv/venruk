# MVP Release Criteria — Venruk Platform (Sprint 8)

**Version:** MVP-1.0  
**Date:** 2026-07-05  
**Branch:** `dev`  
**Certification:** `02_IMPLEMENTATION/evidence/MVP_FREEZE_CERTIFICATION.md`

---

## Scope

This document defines release criteria for the **VPAS platform baseline** (Parts 01–08).
Product Capabilities (PC-01…PC-05) are **out of scope** until Sprint 9.

---

## Mandatory Gates

| # | Criterion | Evidence | Required |
|---|-----------|----------|----------|
| R-01 | All P0 gaps closed (partial acceptable) | `02_GAP_MATRIX.md` | ✅ |
| R-02 | All P1 gaps closed (partial acceptable) | `02_GAP_MATRIX.md` | ✅ |
| R-03 | Weighted implementation ≥ 80% | `05_CODEBASE_STATUS.md` | ✅ |
| R-04 | Architecture compliance ≥ 90% | `07_ARCHITECTURE_COMPLIANCE.md` | ✅ |
| R-05 | Seven coordinators operational | `test_sprint8_mvp_freeze_green.py` | ✅ |
| R-06 | Import law green | `test_layer_imports_green.py` | ✅ |
| R-07 | 2031 frontend wire | Sprint 5 evidence | ✅ |
| R-08 | FND3 auth/audit/compliance | `test_enterprise_fnd3_green.py` | ✅ |
| R-09 | Engineering OS command bus | Sprint 6 evidence | ✅ |
| R-10 | Enterprise licensing + portfolio | Sprint 7 evidence | ✅ |

---

## Non-Blockers (P2+)

The following remain open by design for Gen5+ sprints:

- ENG-0404 Widget SDK, ENG-0415–0417 (Gen6 presentation)
- ENG-0809 Capability Packs, ENG-0813 Enterprise Analytics (Gen6)
- ENG-0900–0907 Future Evolution (Part 09)
- `policy/` deprecated shim (V-05 accepted — migrate post-MVP)

---

## Deployment Profiles

| Profile | Minimum tier | Coordinators required |
|---------|--------------|----------------------|
| Community | FREE | ENG-0000, ENG-0100, ENG-0400 |
| Team | TEAM | + ENG-0300, ENG-0700 |
| Business | BUSINESS | + ENG-0201 (adaptive) |
| Enterprise | ENTERPRISE | + ENG-0800 |

---

## Sign-off Checklist

- [x] Platform coordinator chain integration test PASS
- [x] Sprint 1–7 gate tests PASS
- [x] Gap matrix P0/P1 empty
- [x] MVP certification report published
- [ ] `make test-gate` full pass (run before release tag)
- [ ] `venruk review-pr` dogfood on certification PR

---

## Next Release

**Sprint 9** — Product Capabilities on frozen platform APIs. No VPAS architecture
changes without ADR.
