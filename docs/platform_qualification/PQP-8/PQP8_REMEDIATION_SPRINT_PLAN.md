# PQP-8 Product Review — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **75/100**, certification **CONDITIONAL PASS**  
**Goal:** Move from POC-ready to pilot-validated product; reach **≥ 85/100**.

**Duration:** 6 two-week sprints (12 weeks) — **aligned with PQP-6 Enterprise plan ES10–ES12**  
**Team assumption:** 1 product lead + 1 platform engineer + customer success

**Primary reference:** [PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md](../PQP-6/PQP6_ENTERPRISE_REMEDIATION_SPRINT_PLAN.md)

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P8-G8-01 | V1 | Enterprise CTO score 72 — POC not GA | P8-S0–P8-S4 | Open |
| P8-G8-02 | V1 | No live customer pilot evidence | P8-S3, P8-S4 | Open |

**Release certification condition #2:** Live enterprise pilot validation.

---

## Epic map

| Epic | Name | Sprints | PQP-6 sync |
|---|---|---:|---|
| P8-E1 | Product positioning + POC kit | P8-S0 | ES12 |
| P8-E2 | Scanner baseline GTM (compose not replace) | P8-S1 | ES0–ES5 |
| P8-E3 | Trust + pricing packaging | P8-S2 | ES11 |
| P8-E4 | Design partner pilot | P8-S3 | ES10 |
| P8-E5 | Pilot measurement + case study | P8-S4 | ES12 |
| P8-E6 | PQP-8 re-qualification | P8-S5 | ES13 |

---

## Sprint P8-S0 (Weeks 1–2) — POC playbook alignment

| Task | Deliverable | Finding |
|---|---|---|
| Adopt PQP-6 POC playbook (90-day, day-30 kill switch) | `docs/enterprise/POC_PLAYBOOK.md` | P8-G8-01 |
| Buyer persona matrix (CTO, CISO, Platform, Dev) | GTM doc | P8-G8-01 |
| Tool consolidation ROI worksheet | spreadsheet | P8-G8-01 |

**Exit:** Sales/platform can run bounded POC without custom docs.

---

## Sprint P8-S1 (Weeks 3–4) — Scanner-first product story

| Task | Deliverable | Finding |
|---|---|---|
| Publish Scanner Depth Scorecard (from ES0) | scorecard | P8-G8-01 |
| Integration Catalog v1 for buyers | catalog | P8-G8-01 |
| **Compose Not Replace** sales deck | deck | P8-G8-01 |

**Exit:** Product story leads with scan credibility, not intelligence-only.

---

## Sprint P8-S2 (Weeks 5–6) — Trust + pricing

| Task | Deliverable | Finding |
|---|---|---|
| Public pricing page (Team / Org / Enterprise) | docs/site | P8-G8-01 |
| Trust center (SOC 2 roadmap, pen test status) | trust page | P8-G8-01 |
| Data export guarantee (SARIF + CycloneDX) | buyer doc | P8-G8-01 |

**Exit:** Procurement can begin light diligence.

---

## Sprint P8-S3 (Weeks 7–8) — Design partner pilot launch

| Task | Deliverable | Finding |
|---|---|---|
| Recruit 1–2 design partners (10–50 devs each) | LOI | P8-G8-02 |
| Deploy SaaS POC or certified self-hosted | environment | P8-G8-02 |
| Weekly pilot metrics collection | dashboard | P8-G8-02 |

**Exit:** ≥ 1 active pilot with signed success criteria.

---

## Sprint P8-S4 (Weeks 9–10) — Pilot outcomes

| Task | Deliverable | Finding |
|---|---|---|
| Measure POC success metrics (−30% review fatigue, NPS) | pilot report | P8-G8-02 |
| First case study or anonymized reference | GTM asset | P8-G8-02 |
| Update CTO review target: ≥ 80 enterprise readiness | re-review | P8-G8-01 |

**Exit:** Pilot evidence in PQP-8 evidence bundle.

---

## Sprint P8-S5 (Weeks 11–12) — Re-qualification

| Task | Deliverable |
|---|---|
| Re-run product workflow e2e + adoption assessment | evidence v2 |
| PQP8_CLEARANCE.md | sign-off |

**Target score:** ≥ 85/100

---

## Master plan sync

PQP-8 is largely **executed through PQP-6 Enterprise plan**. This document tracks PQP-8-specific evidence and pilot outcomes.

| Milestone | Owner plan |
|---|---|
| Scanner baseline | PQP-6 ES1–ES4 |
| SaaS MVP | PQP-6 ES10 + IF IS10 |
| Trust/pricing | PQP-6 ES11 |
| POC kit | PQP-6 ES12 |

---

## Sign-off checklist

- [ ] POC playbook published  
- [ ] Scanner-first GTM materials live  
- [ ] Pricing + trust center published  
- [ ] ≥ 1 design partner pilot complete  
- [ ] Case study or reference available  
- [ ] PQP-8 score ≥ 85/100  
