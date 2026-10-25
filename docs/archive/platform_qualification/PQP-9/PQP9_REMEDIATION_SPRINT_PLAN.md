# PQP-9 Documentation Qualification — Remediation Sprint Plan

**Status:** Planning document  
**Source:** [GAP_AUDIT.md](./GAP_AUDIT.md) — score **88/100**, certification **PASS**  
**Goal:** Close V1/Low findings; maintain doc-code parity; reach **≥ 95/100**.

**Duration:** 3 two-week sprints (6 weeks)  
**Team assumption:** 1 technical writer + 1 engineer (review)

**Risk register cross-ref:** R-005 (documentation drift)

---

## Finding inventory

| ID | Class | Finding | Sprint | Status |
|---:|---|---|---:|---|
| P9-G9-01 | V1 | VS Code extension docs not in onboarding runbook | P9-S0 | Open |
| P9-G9-02 | Low | Architecture doc typos (`stracture.md`) | P9-S1 | Open |

---

## Epic map

| Epic | Name | Sprints |
|---|---|---:|
| P9-E1 | Onboarding runbook completeness | P9-S0 |
| P9-E2 | Documentation hygiene + cross-ref audit | P9-S1 |
| P9-E3 | PQP-9 re-qualification | P9-S2 |

---

## Sprint P9-S0 (Weeks 1–2) — Onboarding runbook

| Task | Deliverable | Finding |
|---|---|---|
| Add VS Code extension section to golden path onboarding | `docs/onboarding/` | P9-G9-01 |
| Add MCP setup (Cursor, Claude Desktop) | onboarding | P9-G9-01 |
| Add JetBrains beta section when ES9 ships | onboarding stub | P9-G9-01 |
| Add OSS integration hub (`--with trivy`) when ES4 ships | onboarding stub | P9-G9-01 |

**Exit:** Zero-prior-knowledge path covers CLI + IDE + MCP.

---

## Sprint P9-S1 (Weeks 3–4) — Doc hygiene

| Task | Deliverable | Finding |
|---|---|---|
| Fix/rename `docs/architecture/stracture.md` → `structure.md` | rename + redirects | P9-G9-02 |
| Re-run cross-reference audit vs frozen architecture | xref report | P9-G9-02 |
| Sync PQP remediation plans into README index | platform_qualification README | — |
| Verify all ADRs referenced from PRODUCT_TIER doc | audit | — |

**Exit:** Cross-ref audit green; no broken internal links in qualification docs.

---

## Sprint P9-S2 (Weeks 5–6) — Re-qualification

| Task | Deliverable |
|---|---|
| Re-run onboarding smoke test | evidence v2 |
| API surface enumeration delta check | xref json |
| PQP9_CLEARANCE.md | sign-off |

**Target score:** ≥ 95/100

---

## Master plan sync

| PQP-9 | Sync with | Reason |
|---|---|---|
| P9-S0 VS Code | PQP-3 P3-S1 | DevEx golden path |
| P9-S0 OSS docs | PQP-6 ES4 | Integration catalog |
| P9-S0 JetBrains | PQP-6 ES9 | Plugin beta |
| P9-S1 xref | PQP-6 AR plan | Architecture ADRs |

---

## Sign-off checklist

- [ ] Onboarding covers CLI + VS Code + MCP  
- [ ] Doc typos fixed; structure.md renamed  
- [ ] Cross-ref audit green  
- [ ] PQP remediation index linked  
- [ ] PQP-9 score ≥ 95/100  
