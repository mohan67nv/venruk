# Executive Reporting — Venruk Engineering Operating System

**Status:** Canonical reporting system  
**Date:** 2026-07-05  
**Authority:** Implementation program only — VPAS, Capability Registry, and Sprint Plans are **unchanged**

---

## Purpose

This package replaces mixed completion percentages with **independent engineering dimensions**. Each report measures exactly one thing. No single score combines sprint delivery, architecture depth, coverage, quality, and future roadmap.

---

## Report Index

| Doc | Dimension | Question answered |
|-----|-----------|-------------------|
| [00_ENGINEERING_EXECUTIVE_DASHBOARD.md](00_ENGINEERING_EXECUTIVE_DASHBOARD.md) | **All dimensions (summary only)** | "What is our overall engineering health?" |
| [01_SPRINT_DELIVERY_STATUS.md](01_SPRINT_DELIVERY_STATUS.md) | Sprint execution | "Did we deliver what each sprint promised?" |
| [02_ARCHITECTURE_MATURITY_REPORT.md](02_ARCHITECTURE_MATURITY_REPORT.md) | VPAS implementation depth | "How mature is the architecture in code?" |
| [03_CAPABILITY_COVERAGE_REPORT.md](03_CAPABILITY_COVERAGE_REPORT.md) | Binding coverage | "How many capabilities have any implementation?" |
| [04_CAPABILITY_MATURITY_REPORT.md](04_CAPABILITY_MATURITY_REPORT.md) | Per-capability maturity | "How deep is each capability?" |
| [05_ENGINEERING_QUALITY_REPORT.md](05_ENGINEERING_QUALITY_REPORT.md) | Quality & debt | "Is the codebase healthy and safe?" |
| [06_RELEASE_READINESS_REPORT.md](06_RELEASE_READINESS_REPORT.md) | Release gates | "Can we ship?" |
| [07_REPOSITORY_HEALTH_REPORT.md](07_REPOSITORY_HEALTH_REPORT.md) | Repository hygiene | "Is the repo maintainable?" |
| [08_IMPLEMENTATION_PROGRESS_REPORT.md](08_IMPLEMENTATION_PROGRESS_REPORT.md) | Work tracking | "What's done and what remains?" |
| [09_FUTURE_GENERATION_STATUS.md](09_FUTURE_GENERATION_STATUS.md) | Gen6–Gen10 roadmap | "Where is future work?" |
| [10_ENGINEERING_CONFIDENCE_REPORT.md](10_ENGINEERING_CONFIDENCE_REPORT.md) | Composite confidence | "How confident are we in the platform?" |

---

## Reporting Rules (binding)

1. **One dimension per report** — never merge sprint % with architecture % in the same primary metric.
2. **Future generations isolated** — Gen6–Gen10 tracked in doc 09 only; they do **not** reduce MVP or architecture scores in docs 02–06.
3. **Coverage ≠ maturity** — doc 03 counts binding; doc 04 counts depth.
4. **Sprint delivery ≠ architecture** — doc 01 is execution-only; doc 02 is VPAS depth only.
5. **Executive dashboard (00)** summarizes independent metrics — it does **not** compute a blended "overall completion %."
6. **Evidence standard** — repository verification + test/route evidence; see `02_IMPLEMENTATION/05_CODEBASE_STATUS.md`.

---

## Update Protocol

After each sprint close, update **only** the reports whose dimension changed:

| Event | Update |
|-------|--------|
| Sprint sign-off | 01, 08, 00 |
| Capability promotion | 02, 03, 04, 00 |
| Architecture test change | 02, 05, 10, 00 |
| Release gate change | 06, 00 |
| Gen slice delivery | 09, 01 (if sprint-owned), 00 |
| Repo audit | 07, 10, 00 |

---

## Deprecated Metrics

Do **not** use these as primary executive indicators:

| Deprecated | Replaced by |
|------------|-------------|
| Single "47% completion" | 03 Coverage + 04 Maturity separately |
| Sprint goal % as architecture % | 01 Sprint Delivery + 02 Architecture Maturity |
| MVP ~82% weighted coverage as one number | 06 Release Readiness + 03 Coverage |
| Gen10 missing reducing platform score | 09 Future Generation (isolated) |

---

*Architecture unchanged. Reporting meaningful.*
