# Venruk Roadmap

**Last updated:** 2026-07-02

---

## Active work — Face · Foundation · 2031 close-out

**[Face · Foundation · 2031 Close-out Plan](architecture/05-face(B)/FACE_FOUNDATION_2031_CLOSEOUT.md)** — implementation tracker for all remaining mega-plan work before Gen5–Gen10.

| Track | Status | Remaining |
|-------|--------|-----------|
| **Face** | S10 RC Pass (~90%) | Sign-offs, decision wiring, search UI, cleanup — see close-out §2 |
| **Foundation** | FND6 signed off (~95%) | Doc reconciliation, search route alias, CI schedule — see close-out §3 |
| **2031** | Backend RC + P6-17 GA | **Web console not wired to `/v1/api/*` or SSE** — see close-out §4 |

Implement close-out items in the order in [close-out §6](architecture/05-face(B)/FACE_FOUNDATION_2031_CLOSEOUT.md#6-recommended-implementation-order). Gen5–Gen10 execution waits until close-out sign-off (§9).

---

## Mega plan & session specs (reference)

**[Master Venruk Next-Gen Plan](architecture/05-face(B)/MASTER_VENRUK_NEXTGEN_PLAN.md)** — Face · Foundation · 2031 (original mega plan)

| Part | Document | Delivery status |
|------|----------|-----------------|
| Face (Session 1) | [FINAL_VENRUK_FACE.md](architecture/05-face(B)/FINAL_VENRUK_FACE.md) | S0–S10 delivered · [S10 RC](architecture/05-face(B)/FACE_S10_RC.md) Pass |
| Foundation (Session 2) | [FINAL_VENRUK_FOUNDATION.md](architecture/05-face(B)/FINAL_VENRUK_FOUNDATION.md) | FND1–FND6 delivered · [FND6 sign-off](slo.md#fnd6-sign-off--foundation-complete) |
| 2031 (Session 3) | [FINAL_VENRUK_2031.md](architecture/05-face(B)/FINAL_VENRUK_2031.md) | Y31–Y38 backend RC · frontend integration pending |

**Frontend agreement:** [v1.3 signed](architecture/05-face(B)/VENRUK_FACE_FRONTEND_AGREEMENT_v1.3.md) · v1.4 pending (Workflow mode — close-out F-2)

Architecture diagrams: [05-face(B)/](architecture/05-face(B)/) (`architecture.png`, `venruk_full_architecture_face_to_2031.png`, `Dataflow_and_contract flow.png`, etc.)

---

## Completed — removed from active roadmap

These programs are **done**; they are reference-only, not open work items.

| Program | Evidence |
|---------|----------|
| Architecture Freeze v3 P0 | [FACE_FREEZE_v3_ARB_REPORT.md](architecture/04-product/FACE_FREEZE_v3_ARB_REPORT.md) |
| Face S10 RC (backend + static console) | [FACE_S10_RC.md](architecture/05-face(B)/FACE_S10_RC.md) |
| Foundation FND1–FND6 | [docs/slo.md](slo.md) § FND6 |
| 2031 architecture RC (Y31–Y38) + P6-17 production verifier | [FINAL_VENRUK_2031.md](architecture/05-face(B)/FINAL_VENRUK_2031.md) |
| Native Engine NE-1…NE-8 (launch RC) | [NATIVE_ENGINE_LAUNCH_SIGNOFF.md](architecture/03-integration/native_engine/NATIVE_ENGINE_LAUNCH_SIGNOFF.md) |
| Phase 6 procurement (P6-18) | [BUILD_STATUS_GAP_MATRIX.md](architecture/00-platform/BUILD_STATUS_GAP_MATRIX.md) |

**Not on this roadmap (separate / paused):** Gen5–Gen10 product mega plan (user preparing) · Gen4 billing closeout · must-pause GTM (SOC 2 Type II cert, F500 logos)

---

## Governing & legacy docs

1. [Face Freeze v3 ARB Report](architecture/04-product/FACE_FREEZE_v3_ARB_REPORT.md) — constitutional architecture law (P0 implemented)
2. [Face of Venruk documentation index](architecture/04-product/FACE_OF_VENRUK_INDEX.md)
3. [Master Face Redemption Plan (reference)](architecture/05-face/MASTER_VENRUK_FACE_REDEMPTION_PLAN.md) — superseded for sprint order by mega plan

---

## Platform qualification & integration

4. [PQP Master Remediation Plan](platform_qualification/PQP_MASTER_REMEDIATION_PLAN.md)
5. [Phase 6 Sprint Plan](architecture/03-integration/PHASE6_SPRINT_PLAN.md)
6. [Platform roadmap & gap matrix](architecture/00-platform/PLATFORM_ROADMAP.md) · [BUILD_STATUS_GAP_MATRIX.md](architecture/00-platform/BUILD_STATUS_GAP_MATRIX.md)
7. [Product assessment — July 2026](vision/VENRUK_PRODUCT_ASSESSMENT_2026-07.md)
8. [PR / CI issue learning registry](engineering/PR_ISSUE_LEARNING_REGISTRY.md) · [dataset JSON](engineering/pr_issue_learning_dataset.json) — append via `scripts/engineering/pr_issue_learning.py`; CI enforces on gate-fix PRs
