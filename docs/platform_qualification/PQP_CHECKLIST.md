# PQP Checklist — Mandatory Lifecycle

**Version:** 1.0  
**Applies to:** PQP-1 through PQP-10  
**Rule:** Every PQP must follow this lifecycle exactly. No shortcuts.

---

## Overview

```
┌─────────────┐    ┌─────────────┐    ┌──────────────────┐
│   ENTRY     │───▶│  EXECUTION  │───▶│ EVIDENCE COLLECT │
└─────────────┘    └─────────────┘    └────────┬─────────┘
                                               │
┌─────────────┐    ┌─────────────┐    ┌────────▼─────────┐
│    EXIT     │◀───│ RC CERT     │◀───│   GAP AUDIT      │
└─────────────┘    └─────────────┘    └──────────────────┘
       ▲                                      │
       │           ┌─────────────┐            │
       └───────────│ COMPLETION  │◀───────────┘
                   │   REPORT    │
                   └─────────────┘
```

---

## 1. Entry Criteria

Before starting a PQP, verify all items:

| # | Check | Owner | Evidence |
|---|---|---|---|
| E1 | Program-level entry criteria met | Principal Architect | [PLATFORM_QUALIFICATION_PLAN.md](./PLATFORM_QUALIFICATION_PLAN.md) |
| E2 | Prior dependent PQPs complete (if any) | PQP owner | [PQP_STATUS.md](./PQP_STATUS.md) |
| E3 | `PQP-N/EXECUTION.md` reviewed and approved | PQP owner | EXECUTION.md sign-off |
| E4 | Evidence requirements understood | PQP owner | [PQP_EVIDENCE_MATRIX.md](./PQP_EVIDENCE_MATRIX.md) row for this PQP |
| E5 | Repository/fixture list ready (if applicable) | PQP owner | [PQP_REPOSITORY_MATRIX.md](./PQP_REPOSITORY_MATRIX.md) |
| E6 | Frozen platform tag recorded | PQP owner | Git tag or PLATFORM_STATUS snapshot |

**Gate:** All E* checks pass → status moves from `Planned` to `In Progress`.

---

## 2. Execution

| # | Step | Artifact |
|---|---|---|
| X1 | Execute test plan in `PQP-N/EXECUTION.md` | Test logs, command outputs |
| X2 | Record environment (OS, Python, hardware, profile) | `evidence/environment.md` |
| X3 | Run reject-first analysis | Notes in EXECUTION.md |
| X4 | Capture raw outputs (no manual transcription of metrics) | `evidence/` files |
| X5 | Update [PQP_STATUS.md](./PQP_STATUS.md) completion % | Status table |

**Rule:** Do not modify production code during execution unless a separate implementation sprint is approved.

---

## 3. Evidence Collection

| # | Requirement | Location |
|---|---|---|
| C1 | Every acceptance criterion has a linked artifact | `PQP-N/evidence/` |
| C2 | Metrics include: value, unit, timestamp, command | `evidence/metrics.json` or equivalent |
| C3 | Screenshots/logs for UI/CLI flows | `evidence/` |
| C4 | Competitive comparisons use same repository/fixture | PQP-2 evidence |
| C5 | Update [PQP_EVIDENCE_MATRIX.md](./PQP_EVIDENCE_MATRIX.md) status column | Program root |

**Gate:** All required evidence rows for this PQP show `Collected` or `PASS`.

---

## 4. Gap Audit

| # | Step | Output |
|---|---|---|
| G1 | Assume PQP failed; attempt to reject | `PQP-N/GAP_AUDIT.md` |
| G2 | Compare execution results vs evidence matrix | Gap table in GAP_AUDIT |
| G3 | Classify every finding: RC1 / V1 / V1.1 / Low | Gap table |
| G4 | Cross-reference frozen certifications | No duplicate scope |
| G5 | RC1 count must be 0 to proceed to certification | GAP_AUDIT summary |

**Template sections for GAP_AUDIT.md:**

- Scope audited
- Reject-first findings (table)
- RC1 / V1 / V1.1 / Low summary
- Resolution status
- Recommendation (Proceed / Block)

---

## 5. Certification

| # | Step | Output |
|---|---|---|
| R1 | Independent reviewer (not primary executor) | Named in RC_CERTIFICATION |
| R2 | Score each dimension for this PQP | Score table |
| R3 | Answer mandatory certification questions | RC_CERTIFICATION.md |
| R4 | RC1 must be 0 for PASS | Explicit count |
| R5 | Update [PQP_SCORECARD.md](./PQP_SCORECARD.md) | Program scorecard |

**Verdict:** `PASS` | `CONDITIONAL PASS` (V1 only, documented) | `FAIL`

---

## 6. Completion Report

| # | Section | Required |
|---|---|---|
| P1 | Executive summary | Yes |
| P2 | What was validated | Yes |
| P3 | Evidence index (links to evidence/) | Yes |
| P4 | Findings summary | Yes |
| P5 | Score contribution | Yes |
| P6 | Open V1 items (if any) | Yes |
| P7 | Sign-off | Yes |

Output: `PQP-N/COMPLETION_REPORT.md`

---

## 7. Exit Criteria

Before marking PQP complete:

| # | Check | Evidence |
|---|---|---|
| O1 | GAP_AUDIT.md complete | File exists, RC1 = 0 |
| O2 | RC_CERTIFICATION.md = PASS or CONDITIONAL PASS | Signed |
| O3 | COMPLETION_REPORT.md complete | File exists |
| O4 | All evidence artifacts present | evidence/ inventory |
| O5 | PQP_STATUS.md updated: Complete, 100%, Certified | Status table |
| O6 | PQP_EVIDENCE_MATRIX.md updated | All rows for this PQP |
| O7 | New risks logged in [PQP_RISK_REGISTER.md](./PQP_RISK_REGISTER.md) | If any |
| O8 | Decisions logged in [PQP_DECISION_LOG.md](./PQP_DECISION_LOG.md) | If any |

**Gate:** Status → `Complete`, Certification → `PASS` or `CONDITIONAL PASS`.

---

## PQP Dependency Graph

```
PQP-1 (Repository Validation)
    ├── PQP-5 (Performance) — requires repo fixtures
    ├── PQP-2 (Competitive) — requires repo fixtures
    └── PQP-3 (DevEx) — requires repo fixtures

PQP-4 (Enterprise) — may start after PQP-1 repo matrix draft

PQP-6 (Architecture) — independent; may run in parallel

PQP-7 (Security) — after PQP-1 minimum one repo scanned

PQP-8 (Product) — after PQP-2, PQP-3 evidence available

PQP-9 (Documentation) — independent

PQP-10 (Future Architecture) — after PQP-6, PQP-7 complete
```

---

## Status Values

| Status | Meaning |
|---|---|
| Planned | Not started |
| In Progress | Entry criteria met, execution underway |
| Complete | Exit criteria met |
| Blocked | RC1 or missing dependency |
| Waived | Review Board approved skip (logged in DECISION_LOG) |

---

## Reuse for Future Releases

When qualifying a future release (e.g., post-Phase 6):

1. Copy PQP folder structure.
2. Reset PQP_STATUS to Planned.
3. Update frozen platform references in EXECUTION.md.
4. Re-run full lifecycle — evidence is not carried forward without re-validation.

---

*PQP Checklist v1.0*
