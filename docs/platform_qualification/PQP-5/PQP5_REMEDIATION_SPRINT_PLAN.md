# PQP-5 Performance & Scalability — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **88/100**, certification **PASS**  
**Goal:** Replace simulations with measured data; close **100%** of V1 findings; reach **≥ 92/100**.

**Duration:** 5 two-week sprints (10 weeks)  
**Team assumption:** 1 perf engineer + 1 backend engineer

**Risk register cross-ref:** R-001, R-010

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P5-G5-01 | V1 | Memory RSS not measured per tier | P5-S0 | Open |
| P5-G5-02 | V1 | API p50/p95/p99 latency not measured | P5-S1 | Open |
| P5-G5-03 | V1 | 100/1000 repo fleet simulated not executed live | P5-S2, P5-S3 | Open |

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P5-E1 | Memory profiling per tier | P5-S0 |
| P5-E2 | API latency benchmarks | P5-S1 |
| P5-E3 | 100-repo live fleet | P5-S2 |
| P5-E4 | 1000-repo stress + extrapolation validation | P5-S3 |
| P5-E5 | PQP-5 re-qualification | P5-S4 |

---

## Sprint P5-S0 (Weeks 1–2) — Memory profiling

| Task | Deliverable | Finding |
|---|---|---|
| RSS/heap profiling for small/medium/large/monorepo scans | `evidence/memory/` | P5-G5-01 |
| Document memory budgets per tier | SLA doc update | P5-G5-01 |
| Alert threshold for OOM risk on 8GB CI runner | ops note | P5-G5-01 |

**Exit:** Memory measured on all 4 pipeline tiers.

---

## Sprint P5-S1 (Weeks 3–4) — API latency

| Task | Deliverable | Finding |
|---|---|---|
| Load test `/health`, `/latest_scan`, workspace build endpoints | k6 or locust scripts | P5-G5-02 |
| p50/p95/p99 under 5 concurrent users | latency report | P5-G5-02 |
| Cross-ref IF IS7 workspace cache impact | before/after | P5-G5-02 |

**Exit:** API latency baselines published.

---

## Sprint P5-S2 (Weeks 5–6) — 100-repo live fleet

| Task | Deliverable | Finding |
|---|---|---|
| Generate or clone 100-repo fleet fixture | `fixtures/fleet-100/` | P5-G5-03 |
| Execute fleet scan job; measure wall time + per-repo SLA | `evidence/fleet-100-live.json` | P5-G5-03 |
| Compare simulated 67s vs measured | validation report | P5-G5-03 |

**Exit:** 100-repo fleet measured (not simulated).

---

## Sprint P5-S3 (Weeks 7–8) — 1000-repo stress

| Task | Deliverable | Finding |
|---|---|---|
| Fleet registry scalability (cross-ref IF IS11) | infra | P5-G5-03 |
| 1000-repo extrapolation: sample 100 + statistical model OR full run | evidence | P5-G5-03 |
| Job orchestration requirement doc for Phase 6 (DR-P6-002) | PQP_PHASE6 | P5-G5-03 |

**Exit:** 1000-repo plan validated; job queue requirement qualified.

---

## Sprint P5-S4 (Weeks 9–10) — Re-qualification

| Task | Deliverable |
|---|---|
| Update SLA tables with measured memory + latency | summary.json v2 |
| Monorepo benchmark for PQP-6 ES8 | cross-ref |
| PQP5_CLEARANCE.md | sign-off |

**Target score:** ≥ 92/100

---

## Master plan sync

| PQP-5 | Sync with | Reason |
|---|---|---|
| P5-S1 API | PQP-6 IF IS7, IS8 | Cache + rate limits |
| P5-S3 1000-repo | PQP-6 IF IS11, AR AS2 | Fleet + job queue |
| P5-S2 100-repo | PQP-1 P1-S4 | Fleet validation |
| P5-S4 monorepo | PQP-6 ES8 | Published benchmarks |

---

## Sign-off checklist

- [ ] Memory RSS per tier measured  
- [ ] API p50/p95/p99 documented  
- [ ] 100-repo fleet live (not simulated)  
- [ ] 1000-repo stress qualified  
- [ ] PQP-5 score ≥ 92/100  
