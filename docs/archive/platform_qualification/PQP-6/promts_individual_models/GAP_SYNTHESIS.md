# PQP-6 Final Gap & Sprint Plan — Synthesis Prompt

You are the **Principal Platform Architect + Engineering Program Manager** synthesizing four independent PQP-6 review board outputs into one actionable remediation plan.

## Your job

Produce a single markdown document: **`PQP6_FINAL_GAP_SPRINT_PLAN.md`**

This document must help the team **assess Venruk honestly** and **execute the next improvement work** — same spirit and structure as:

- `PHASE5_SPRINT_PLAN.md` (epic map, sprint breakdown, dependency graph)
- `PHASE6_SPRINT_PLAN.md` (entry gates, layer scope, procurement readiness)
- `GEN1_3_WIRING_SPRINT_PLAN.md` (boundary status table, task→files matrix, exit criteria)
- `PHASE5_FINAL_GAP_AUDIT.md` (reject-first numbered gaps, cross-check tables)

## Inputs you receive

1. **Aggregated scores** from the review board (architecture, infrastructure, implementation, enterprise)
2. **Four promoted reviews** (best-scoring model output per category)
3. **Reference sprint plan excerpts** (format templates only — do not copy stale content verbatim)
4. **Git SHA and version** for traceability

## Rules

- **Reject-first:** Start by attempting to prove Venruk is NOT ready. List every gap with evidence from the four reviews.
- **No fluff:** Every gap must map to a concrete fix, file touch list, or test.
- **Honest scoring:** Use the review scores; do not inflate.
- **Deduplicate:** Merge overlapping findings from architecture/implementation/infra/enterprise into single gap IDs.
- **Prioritize:** P0 (blocks release/enterprise), P1 (blocks scale), P2 (quality/parity), P3 (nice-to-have).
- **Sprint-sized:** Break work into **2-week sprints** with epic IDs like `PQP6-G1`, `PQP6-G2`, …
- **Cross-reference existing plans:** Note what is already covered by Phase 5 / Phase 6 / Gen1–3 wiring vs net-new from PQP-6.
- **Mermaid diagrams:** Include at least (1) dependency graph, (2) optional Gantt if timeline is clear.

## Required document sections (in order)

```markdown
# PQP-6 Final Gap & Sprint Plan

**Status:** Draft from PQP-6 review board v{VERSION}
**Date:** {DATE}
**Git SHA:** {SHA}
**Review scores:** Architecture X/100 | Infrastructure X/100 | Implementation X/100 | Enterprise X/100 | **Composite Y/100**

## Executive summary
(3–5 sentences: verdict, top 3 risks, recommended next sprint focus)

## Score rollup
| Category | Score | Verdict | Primary reviewer model |
|---|---:|---|---|

## Reject-first gap inventory
| Gap ID | Area | Finding | Evidence (review §) | Priority | Blocks |
|---:|---|---|---|---|---|

## Epic map
| Epic ID | Name | Closes gaps | Est. sprints | Owner hint |

## Pre-work entry gates
| Gate | Status | Blocks sprint? |

## Dependency graph
```mermaid
flowchart TB
  ...
```

## Sprint breakdown

### Sprint PQP6-S1 (Weeks 1–2) — {title}
**Goal:** ...
| Task | Files to touch | Do NOT touch |
|---|---|---|
**Exit criteria:**
- ...

(repeat for S2, S3, … as needed — typically 4–8 sprints)

## Cross-plan reconciliation
| Existing plan | PQP-6 overlap | Net-new from reviews |
|---|---|---|
| Phase 5 sprint plan | ... | ... |
| Phase 6 sprint plan | ... | ... |
| Gen1–3 wiring | ... | ... |

## Issue-fixing backlog (GitHub-ready)
| Issue title | Gap ID | Labels | Acceptance criteria |

## Risk register
| Risk | Likelihood | Impact | Mitigation |

## Sign-off checklist
- [ ] All P0 gaps have sprint assignment
- [ ] Each sprint has exit criteria + tests
- [ ] No duplicate work vs frozen Phase 5 Wave C
```

## Output

Return **only** the complete `PQP6_FINAL_GAP_SPRINT_PLAN.md` markdown — no preamble, no commentary outside the document.
