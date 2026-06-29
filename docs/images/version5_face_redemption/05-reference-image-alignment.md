# Reference Image vs Venruk v5.1 Architecture — Alignment Check

**Reference:** "VENRUK – COMPLETE ARCHITECTURE & EVOLUTION WORKFLOW" (attached 2026-06-28)  
**Compared to:** `01-full-stack-architectural-workflow.mmd` v5.1 + MASTER redemption plan

---

## Verdict: **On track — not drifting**

The reference image and our architecture describe the **same spine**. Differences are **layout and naming**, not direction. v5.1 diagram was reorganized to match the reference layout.

---

## Layer-by-layer mapping

| Reference image | Venruk v5.1 / codebase | Match |
|-----------------|--------------------------|-------|
| Compute Plane (frozen) | `ScanService`, scanners, correlation, governance, review | ✅ Same |
| Persistence — IntelligenceSnapshot | `contracts/snapshot.py`, `.venruk/store/snapshots/` | ✅ Same |
| Finding entities / event log / trend store | `event_log.py`, `trend_store.py`, lifecycle hooks | ✅ Same |
| Domain Intelligence — WorkspaceBuilder | `workspace/builder.py`, `FaceService`, `EngineeringWorkspace` | ✅ Same role |
| Diff Engine | `workspace/diff.py` | ✅ Same |
| Engineering Intelligence Services | `intelligence/services/` bundle | ✅ Same |
| Decision Queue, Recommendations | projections + F9 Decision Intel planned | ✅ Same (partial impl) |
| Contract Plane | `ScanReport v1`, `ReportProfile` | ✅ Same |
| Projection Plane — read optimized | `ProjectionBuilder`, `ReadModelCache`, widget catalog | ✅ Same |
| Experience / Web Console | Face Redemption F1–F12, `dashboard/web/` | ✅ Same (in progress) |
| Export surfaces (SARIF, JSON, PDF, MD) | `scan_report_renderer.py` | ✅ Same |
| Developer Experience (CLI, PR, MCP, IDE, Web) | All wired in Face P0 | ✅ Same |
| Async Event Bus | `event_bus.py`, `event_log.py` — RFC for full bus | 🟡 Partial (hooks exist) |
| Evolution Gen1–4, Phase 5–6 | Frozen platform generations | ✅ Same |
| GA-5 Repository Intel | Gen5 / 2031 Cap 6 Memory | ✅ Mapped post-Face |
| GA-6 AI Engineering | 2031 Cap 2 Provenance + Gen4 | ✅ Mapped |
| GA-7 Enterprise Org | Gen7 Organization Intelligence | ✅ Mapped |
| GA-8 Agent Platform | MCP + Gen8 in gen4_gen10 doc | ✅ Mapped |
| 9-step E2E journey | `04-full-stack-product-journey.mmd` | ✅ Now explicit |
| Cross-cutting (RBAC, observability, residency) | Trust + Foundation sprint | ✅ Same |
| Feedback loop Actions → Engines | Outcome engine, Gen3, suppressions | 🟡 Planned F11/Fdn |

---

## Intentional additions in v5 (not in reference image)

These **extend** the reference — not drift:

| Addition | Why |
|----------|-----|
| **Experience Layer** (Static vs Adaptive) | Face vs 2031 fork from your diagrams |
| **VDS + 65 widgets + 9 modes** | Face Redemption scope |
| **TierFeatureGate** | Profile/tier access from 2031_V2 |
| **Foundation track** (SLO, SSE, notifications) | INTELLIGENCE_FOUNDATION |
| **Wave B / PQP deferred** | Explicit gate before qualification |

---

## What the old v5.0 dense diagram did wrong

| Problem | Fix in v5.1 |
|---------|-------------|
| Gen1–4 internal pipelines dominated the canvas | Moved to dashed "platform context" sidebar |
| Face spine not visible as vertical flow | **8 numbered planes** top→bottom |
| No 9-step journey | Footer journey bar + `04-*.mmd` |
| Event bus missing | Right column with async dotted lines |
| Export vs Interactive surfaces mixed | Split bottom subgraphs |

---

## Minor gaps to close in docs (not architecture drift)

1. Rename **WorkspaceBuilder** ↔ **FaceService** in diagrams consistently (same seam, two names in code).
2. Promote **Event Bus** from RFC to Foundation sprint deliverable (reference treats it as first-class).
3. Add **Decision & Action Log** as explicit persistence entity (reference has it; we have event_log + defer Decision Records).

---

*Alignment review · 2026-06-28 · no implementation*
