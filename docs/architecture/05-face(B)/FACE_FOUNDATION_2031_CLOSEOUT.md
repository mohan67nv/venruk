# Face · Foundation · 2031 — Close-out Plan

**Status:** 📋 **Implementation tracker — not started**  
**Last updated:** 2026-07-01 (2031 Session 3 amendments A–C added)  
**Owner:** Product + full stack  
**Scope:** Close all remaining work for the mega plan’s three parts **before** Gen5–Gen10 execution begins.  
**Out of scope:** Gen4 platform expansion, Gen5–Gen10 product depth (separate mega plan), Native Engine NE program (complete), Phase 4 billing, must-pause GTM (SOC 2 Type II cert, F500 logos).

**Related:**

| Doc | Role |
|-----|------|
| [MASTER_VENRUK_NEXTGEN_PLAN.md](./MASTER_VENRUK_NEXTGEN_PLAN.md) | Original mega plan (Face · Foundation · 2031) |
| [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md) | Face session spec (S0–S10) |
| [FINAL_VENRUK_FOUNDATION.md](./FINAL_VENRUK_FOUNDATION.md) | Foundation session spec (FND1–FND6) |
| [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md) | 2031 session spec (Y31–Y38) |
| [FACE_S10_RC.md](./FACE_S10_RC.md) | Face RC sign-off record |
| [docs/slo.md](../../slo.md) | FND6 Foundation sign-off |
| [docs/ROADMAP.md](../../ROADMAP.md) | Roadmap hub |

---

## Executive summary

| Track | Backend / tests | Web console | Honest status | Close-out effort |
|-------|-----------------|-------------|---------------|------------------|
| **Part 1 — Face** | ✅ S10 RC Pass | ✅ Static 10-mode console | **~90%** | Small — polish + wiring |
| **Part 2 — Foundation** | ✅ FND6 signed off | N/A (backend-only) | **~95%** | Minimal — doc + Face wiring |
| **Part 3 — 2031** | ✅ Y31–Y38 + P6-17 GA · **amendments A–C not done** | ❌ Not wired into React shell | **Backend RC; amendments + UX pending** | **Largest bucket** |

**Naming split (do not conflate):**

- **Native Engine NE-1…NE-8** — scanner certification program. **Complete.** Separate from this close-out.
- **Venruk 2031 (this doc)** — adaptive workspace (tier gate, memory, watch, 2031 modes). Backend RC complete; **Face web app still uses `/api/workspace/*` only.**

**Definition of done for this close-out:** All checkboxes in §5–§7 marked complete, stale doc contradictions reconciled (§8), and a single sign-off row in §9.

---

## 1. What is already complete (do not re-implement)

### Part 1 — Face

| Deliverable | Evidence |
|-------------|----------|
| Architecture Freeze v3 + P0 pipeline | [FACE_FREEZE_v3_ARB_REPORT.md](../04-product/FACE_FREEZE_v3_ARB_REPORT.md) · `FaceService` · ScanReport schema · projections |
| S0–S10 sprints | 14 test files under `tests/unit/face/` · `test_face_s10_green.py` |
| S10 RC Pass (2026-06-29) | [FACE_S10_RC.md](./FACE_S10_RC.md) — 10 modes, WCAG, bundle budget, 30-second engineering hero |
| Static web console | `src/venruk/dashboard/web/` — shell, 65-widget registry, ⌘K, responsive layout |
| Face BFF paths | `/api/workspace/view/*`, `/meta`, `/report` via `bff-fetch.ts` |

### Part 2 — Foundation

| Deliverable | Evidence |
|-------------|----------|
| FND1 — SLOs, observability | `test_observability_fnd1_green.py` |
| FND2 — Storage tiers, residency, encryption | `test_storage_tiers_fnd2_green.py` |
| FND3 — Auth scopes, rate limits, audit, GDPR | `test_enterprise_fnd3_green.py` |
| FND4 — SSE, scan CRUD, fleet materializer | `test_realtime_fnd4_green.py` · `dashboard/realtime.py` |
| FND5 — Notifications, webhooks, brief scheduler | `test_notifications_fnd5_green.py` |
| FND6 — Future hooks, perf gates, adversarial suite | `test_future_hooks_fnd6_green.py` · [docs/slo.md](../../slo.md) § FND6 Sign-off |
| Event bus + SSE backend | `platform/sse.py` · `contracts/events.py` |

### Part 3 — 2031 (backend / CLI / verification)

| Deliverable | Evidence |
|-------------|----------|
| Y31–Y38 architecture RC | [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md) · `tests/architecture/test_2031_*.py` |
| Phase 6 production GA (P6-E9 / P6-17) | `phase6/evidence/p6-17-2031-production.json` · `test_phase6_2031_production_verifier_p6_17.py` |
| TierFeatureGate, fingerprint, memory, watch | `platform/tier_gate.py` · `intelligence/fingerprint.py` · `cli/commands/watch.py` |
| `/v1/api/*` BFF routes | `dashboard/v1_routes.py` |
| Privacy sign-off | [2031_PRIVACY_MEMORY_SIGNOFF.md](../../compliance/2031_PRIVACY_MEMORY_SIGNOFF.md) |

**Not complete (2031 Session 3 amendments — see §4.3):** `FleetPatternAggregator` · `GET /v1/api/intelligence/fleet-stats/{rule_id}` · demo fingerprint scenario test · `GET /v1/api/compliance/dsb-export`

---

## 2. Part 1 — Face — remaining work

### 2.1 Partial (acceptable at RC; polish optional)

| ID | Item | Notes | Priority |
|----|------|-------|----------|
| F-P1 | Law 5 — chart action footers | Trend charts labelled; full footers deferred | P3 optional |
| F-P2 | Law 10 — deep evidence drill-down | CLI Fix now works; full drill-down deferred | P2 |
| F-P3 | Batch B/C/D widget fidelity | Slugs registered; many use template StatGrid vs full [WIDGETS.md](./WIDGETS.md) designs | P3 optional |
| F-P4 | Frontend component unit tests | Gates via `npm run test:s10`, a11y, bundle — no vitest/jest per-component suite | P3 optional |

### 2.2 Required for Face close-out

| ID | Item | Current state | Target | Code / doc touchpoints |
|----|------|---------------|--------|------------------------|
| F-1 | Face RC git tag | Doc says “ready for tag” | Tag on `dev` (e.g. `face-rc-2026-06-29`) | Release process |
| F-2 | Frontend Agreement v1.4 | v1.3 signed; 10th Workflow mode shipped | Formal v1.4 sign-off for mode count | [VENRUK_FACE_FRONTEND_AGREEMENT_v1.3.md](./VENRUK_FACE_FRONTEND_AGREEMENT_v1.3.md) → v1.4 |
| F-3 | Manual persona walkthrough | Frontend lead sign-off pending | 6 persona × 10 mode walkthrough signed | [FACE_S10_RC.md](./FACE_S10_RC.md) § Sign-off |
| F-4 | Assign / Defer / Dismiss → backend | UI in `DecisionQueueWidget.tsx`; Defer local-only | Wire to Foundation audit / memory API | `DecisionQueueWidget.tsx` · audit routes |
| F-5 | Orphan component cleanup | Legacy unused components in tree | Remove or wire: `CTOScoreCard.tsx`, `VulnerabilitiesTable.tsx`, `FleetHealth.tsx` | `dashboard/web/src/components/` |
| F-6 | Active PR in topbar | Deferred from S10 | Show active PR context when available | `useWorkspaceTopbar.ts` · Foundation hooks |
| F-7 | Workspace search UI | ⌘K local filter only | Connect to Foundation search API | FND5 search · shell ⌘K |

### 2.3 Optional polish (not blockers)

| ID | Item |
|----|------|
| F-O1 | Widget virtualization for lists > 100 items |
| F-O2 | Lighthouse CI automation (bundle budget proxy already passes) |

### 2.4 Explicitly out of scope (Face close-out)

- **Face Wave B / MRP-05 product surfaces** — post-2031 per mega plan; not started by design.
- **Phase 5 Wave B** — frozen PASS in platform roadmap; different concept from Face Wave B.

---

## 3. Part 2 — Foundation — remaining work

Foundation **engineering is complete** (FND6 sign-off 2026-06-30). Remaining items are documentation reconciliation and Face wiring (cross-track with §2.2).

| ID | Item | Current state | Target | Touchpoints |
|----|------|---------------|--------|-------------|
| FN-1 | Spec checkbox reconciliation | [FINAL_VENRUK_FOUNDATION.md](./FINAL_VENRUK_FOUNDATION.md) still `[ ]` | Mark FND1–FND6 ✅; link to [docs/slo.md](../../slo.md) | Doc only |
| FN-2 | Search route naming | Spec: `/api/workspace/search`; code may use `/api/search` | Align path or document alias in OpenAPI + spec | `dashboard/server.py` · spec |
| FN-3 | Decision action API for Face | Backend exists | Expose stable contract for F-4 | Audit / assignment endpoints |
| FN-4 | Adversarial suite on quarterly CI | Suite exists (`test_adversarial_green.py`) | Confirm scheduled CI job, not one-off | `.github/workflows/` |

---

## 4. Part 3 — 2031 — remaining work

**Critical gap:** React Face console does not consume 2031 capabilities. Backend and `/v1/api/*` routes exist; the shell still uses static Face BFF only.

```text
Current:  view-routes.ts → /api/workspace/view/*  (10 static FACE_MODES)
Target:   tier-gated modes from /v1/api/workspace/modes + adaptive composition + SSE
```

| Capability | Backend | Frontend web today |
|------------|---------|-------------------|
| Tier-gated modes | ✅ `v1_routes.py` | ❌ Static `FACE_MODES` (10 modes) |
| Adaptive composition (Business/Enterprise) | ✅ `TierFeatureGate`, `AdaptiveCompositionEngine` | ❌ Static `/api/workspace/view/*` |
| Live SSE patches (FND4 + Y36) | ✅ | ❌ No `EventSource` in `dashboard/web/` |
| Conversation / “Ask Venruk” | ✅ v1 API | ❌ Not in shell |
| TrustBadge / 2031 VDS on all surfaces | Partial | `TrustBadge.tsx` exists; not full 2031 wiring |

### 4.1 Required for 2031 product close-out

| ID | Item | Target | Touchpoints |
|----|------|--------|-------------|
| Y-1 | Wire web console to `/v1/api/*` | Modes, tier headers, adaptive composition replace or augment static BFF | `bff-fetch.ts` · `view-routes.ts` · `v1_routes.py` |
| Y-2 | SSE live updates in shell | `EventSource` subscribes to FND4 stream; patches widgets without full reload | `WorkspaceShell` · `realtime.py` |
| Y-3 | Tier-gated sidebar modes | Sidebar populated from `/v1/api/workspace/modes`, not hardcoded `FACE_MODES` | Shell layout · `tier_gate.py` |
| Y-4 | Conversation panel | “Ask Venruk” / conversation mode in React shell | v1 conversation routes · new panel component |
| Y-5 | Persona matrix on real UI | Extend P6-13 pattern — staging walkthrough, not TestClient-only | Staging + test plan |
| Y-6 | TrustBadge + 2031 VDS consistency | Tier/trust signals on all 2031-enabled surfaces | VDS components under `web/src/vds/` |

### 4.2 Explicitly out of scope (2031 close-out)

| Item | Reason |
|------|--------|
| Mobile app, wallboard/TV, IDE webview | Separate product surfaces |
| Gen5–Gen9 product depth (org memory, agent platform) | User mega plan Gen5–Gen10 — **except** narrow `FleetPatternAggregator` (Amendment A), now 2031 in-scope |
| Re-running full P6-17 verifier | Already PASS — re-audit only if Y-1…Y-6 or amendments A–C change contracts |

### 4.3 2031 Session 3 amendments (additive — incorporate when Session 3 / close-out resumes)

These three items were added to the 2031 scope **after** [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md) was written. They are **additive** — nothing else in the mega plan changes. Track implementation here until merged into the session spec.

**Session 3 start note:** Before reading `FINAL_VENRUK_2031.md`, implement these amendments in their respective phases (Part 5.1, Part 3, Part 9).

---

#### Amendment A — FleetPatternAggregator (cross-tenant learning, narrow form)

**Status:** ❌ **Not implemented** (no code, no endpoint, no tests)

**Spec target:** Part 5.1 Memory Intelligence in [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md) — pulled forward from Gen9 federated learning in **anonymised statistical form only**.

| Requirement | Detail |
|-------------|--------|
| Class | `FleetPatternAggregator` in `src/venruk/intelligence/memory/store.py` (or adjacent memory module) |
| `record_outcome(rule_id, outcome)` | Increment global counters `{rule_id: {fixed, false_positive, accepted_risk}}` — **never** store `tenant_id`, code, or file paths |
| `get_fleet_stats(rule_id)` | Return `FleetPatternStats`: `false_positive_rate`, `fix_rate`, `avg_time_to_fix` |
| BFF | `GET /v1/api/intelligence/fleet-stats/{rule_id}` → `FleetPatternStats` |
| UX copy | Decision Queue: e.g. *"Fleet-wide: 23% false positive rate for this rule in Go"* |
| Opt-in | **Default ON**; tenant settings toggle. Opting out stops **both** contributing to and reading from fleet stats |

**Interim learning corpus (until Y-A1 ships):** append resolved PR/CI incidents to [PR Issue Learning Registry](../../engineering/PR_ISSUE_LEARNING_REGISTRY.md) · [pr_issue_learning_dataset.json](../../engineering/pr_issue_learning_dataset.json) — maps to `false_positive` / `fixed` outcomes and auto-fix patterns.

**Close-out IDs:** Y-A1 (aggregator + storage) · Y-A2 (BFF endpoint + tier gate) · Y-A3 (Decision Queue surfacing) · Y-A4 (tenant opt-out setting)

---

#### Amendment B — Fingerprint stability demo scenario

**Status:** ⚠️ **Partial** — engine + architecture tests exist; **dedicated demo test + marketing path not done**

**Existing (do not duplicate blindly):**

- `FindingFingerprintEngine` + `FindingTransition("moved")` in `src/venruk/intelligence/fingerprint.py`
- `tests/architecture/test_2031_architecture_green.py` — rename, line shift, moved transition (unit-level, not full re-scan demo)

**Still required (Part 3 Finding Fingerprinting):**

| Requirement | Detail |
|-------------|--------|
| Test file | `tests/intelligence/test_fingerprint_demo_scenario_green.py` |
| Scenario | Finding in file `A` line 10 → file renamed `A`→`B` → code reformatted (indent + var rename) → re-scan |
| Assertions | **Same `finding_id`** returned (not a new finding); `FindingTransition("moved")` with `old_path`, `new_path` |
| Product | Highlight in demo: competitor re-flags as NEW finding vs Venruk tracks same finding across rename |

**Close-out IDs:** Y-B1 (demo scenario test green) · Y-B2 (wire `old_path`/`new_path` on transition if missing) · Y-B3 (procurement/demo script referencing side-by-side)

---

#### Amendment C — Compliance Mode DSB export (German/EU market)

**Status:** ❌ **Not implemented** (pieces exist; branded one-click export not assembled)

**Existing building blocks (reuse, do not rebuild):**

- `build_compliance_export()` — control mapping, suppression audit (`src/venruk/compliance/export.py`)
- FND3 audit trail, data residency, SOC2 mapping specs from Foundation sprint

**Still required (Part 9 BFF endpoints):**

| Requirement | Detail |
|-------------|--------|
| Endpoint | `GET /v1/api/compliance/dsb-export` |
| Package contents | GDPR data residency proof (`data_residency` field history per snapshot) · full audit trail export · SOC2 control mapping (confirm wired) · signed PDF summary **German + English** |
| Scope | Single-click export for German **Datenschutzbeauftragter** requests — assembles existing Foundation compliance pieces |

**Close-out IDs:** Y-C1 (dsb-export BFF handler) · Y-C2 (residency history + audit assembly) · Y-C3 (signed DE/EN PDF) · Y-C4 (Compliance mode UI export button)

---

## 5. Doc reconciliation (do with or immediately after implementation)

| Doc | Stale claim | Correct state |
|-----|-------------|---------------|
| [FACE_OF_VENRUK_INDEX.md](../04-product/FACE_OF_VENRUK_INDEX.md) | “Wave B not started” | Means **Face/MRP-05 post-2031 surfaces**, not Phase 5 Wave B (frozen PASS) |
| [FACE_FREEZE_v3_ARB_REPORT.md](../04-product/FACE_FREEZE_v3_ARB_REPORT.md) §18 | “2031 blocked until Foundation RC” | **Stale** — FND6 + 2031 backend RC are done; frontend 2031 integration remains |
| [MASTER_VENRUK_NEXTGEN_PLAN.md](./MASTER_VENRUK_NEXTGEN_PLAN.md) header | “Planning only” | Update to reflect delivered vs close-out remaining when work completes |
| [FINAL_VENRUK_FOUNDATION.md](./FINAL_VENRUK_FOUNDATION.md) | All checkboxes empty | Match FND6 sign-off in [docs/slo.md](../../slo.md) |
| P6-17 “2031 production GA” | Implies full dashboard UX | **Platform verifier criteria** — not full dashboard UX parity until Y-1…Y-6 |
| [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md) | Written before amendments A–C | Merge §4.3 into Part 5.1, Part 3, Part 9 when implementing |

---

## 6. Recommended implementation order

Execute in this order when implementation resumes:

```text
Phase A — Foundation doc + API hygiene     FN-1, FN-2, FN-4
Phase B — Face wiring tail                 F-4, F-6, F-7, F-5
Phase C — Face sign-off                    F-1, F-2, F-3
Phase D1 — 2031 amendments (backend)         Y-B1 → Y-A1 → Y-A2 → Y-C1 → Y-C2 → Y-C3
Phase D2 — 2031 frontend integration        Y-1 → Y-2 → Y-3 → Y-4 → Y-A3 → Y-C4 → Y-5 → Y-6
Phase E — Doc reconciliation               §5 + ROADMAP + FINAL_VENRUK_2031 amendments A–C
Phase F — Optional polish                  F-P*, F-O*, FN-3 hardening · Y-B3 demo script
```

**Estimated critical path:** Phase D2 (2031 frontend) dominates effort. **Y-B1** (fingerprint demo test) and **Y-A1** (fleet aggregator) are high-value, demoable backend work and can start in parallel with Phase A–C. **Y-C*** assembles existing Foundation pieces — medium effort once endpoint shape is fixed.

---

## 7. Master checklist

Copy status to `[ ]` → `[x]` as work completes.

### Part 1 — Face

- [ ] F-1 Face RC git tag
- [ ] F-2 Frontend Agreement v1.4
- [ ] F-3 Manual persona walkthrough sign-off
- [ ] F-4 Assign / Defer / Dismiss backend wiring
- [ ] F-5 Orphan component cleanup
- [ ] F-6 Active PR in topbar
- [ ] F-7 Workspace search UI

### Part 2 — Foundation

- [ ] FN-1 FINAL_VENRUK_FOUNDATION.md reconciled with FND6
- [ ] FN-2 Search route aligned or aliased
- [ ] FN-3 Decision action API stable for Face
- [ ] FN-4 Adversarial suite on quarterly CI

### Part 3 — 2031 (frontend integration)

- [ ] Y-1 Web console → `/v1/api/*`
- [ ] Y-2 SSE live updates in shell
- [ ] Y-3 Tier-gated sidebar modes
- [ ] Y-4 Conversation panel
- [ ] Y-5 Persona matrix on real UI
- [ ] Y-6 TrustBadge / 2031 VDS consistency

### Part 3 — 2031 Session 3 amendments (§4.3)

**Amendment A — FleetPatternAggregator**

- [ ] Y-A1 `FleetPatternAggregator` + anonymised counter storage (no tenant/code/path)
- [ ] Y-A2 `GET /v1/api/intelligence/fleet-stats/{rule_id}`
- [ ] Y-A3 Decision Queue fleet-stats surfacing
- [ ] Y-A4 Tenant opt-out toggle (default ON; no contribute + no read when off)

**Amendment B — Fingerprint demo scenario**

- [ ] Y-B1 `tests/intelligence/test_fingerprint_demo_scenario_green.py` (rename + reformat + same `finding_id`)
- [ ] Y-B2 `FindingTransition("moved")` exposes `old_path` / `new_path` if not already
- [ ] Y-B3 Product demo script (competitor re-flag vs Venruk stable ID)

**Amendment C — DSB compliance export**

- [ ] Y-C1 `GET /v1/api/compliance/dsb-export`
- [ ] Y-C2 Residency history + audit trail assembly in export package
- [ ] Y-C3 Signed PDF summary (German + English)
- [ ] Y-C4 Compliance mode UI — branded one-click export button

### Documentation

- [ ] §5 doc reconciliation complete
- [ ] [docs/ROADMAP.md](../../ROADMAP.md) updated — close-out section removed when all above done
- [ ] §9 final sign-off recorded

---

## 8. Verification commands

```bash
# Face RC gates
pytest tests/unit/face/ -q
cd src/venruk/dashboard/web && npm run test:s10

# Foundation
pytest tests/unit/foundation/ tests/unit/test_*_fnd*_green.py tests/unit/test_adversarial_green.py -q

# 2031 backend / architecture
pytest tests/architecture/test_2031_*.py tests/architecture/test_y38_ga_gate_green.py -q
pytest tests/architecture/test_phase6_2031_production_verifier_p6_17.py -q

# 2031 Session 3 amendments (when implemented)
pytest tests/intelligence/test_fingerprint_demo_scenario_green.py -q   # Y-B1
# pytest tests/intelligence/test_fleet_pattern_aggregator_green.py -q  # Y-A1 (add when built)
# pytest tests/compliance/test_dsb_export_green.py -q                  # Y-C1 (add when built)

# After Y-1…Y-6: add E2E / staging persona matrix (Y-5)
```

---

## 9. Final sign-off (complete when §7 is all `[x]`)

| Role | Name | Date | Status |
|------|------|------|--------|
| Product owner | | | Pending |
| Frontend lead | | | Pending |
| Backend lead | | | Pending |
| Architecture | | | Pending |

**Close-out tag (when signed):** `face-foundation-2031-closeout-YYYY-MM-DD`

---

## 10. After close-out

When this document’s §7 checklist is complete:

1. Archive or mark this doc **✅ Complete** in header status.
2. Remove active close-out items from [docs/ROADMAP.md](../../ROADMAP.md).
3. Begin **Gen5–Gen10 mega plan** execution (user-owned planning document — not part of this close-out).
