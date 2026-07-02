# Master Venruk Competitive Matrix — Outline (NE-8 deliverable)

**Status:** 🔜 **Shell only** — populated at NE-8 launch  
**Purpose:** Single authoritative comparison of **Venruk full platform** (native engine + intelligence + governance + workspace) vs **all competitors**  
**Date drafted:** 2026-07-01

---

## What this document will contain (NE-8)

After NE-8, this becomes **`MASTER_VENRUK_COMPETITIVE_MATRIX.md`** — the document you requested: every feature/metric row, Venruk vs the full field, with evidence links.

### Competitor sets (tabs)

| Set | Tools | Source doc |
|---|---|---|
| **A — Verification & SAST** | SonarQube, GHAS, Semgrep, Veracode, Checkmarx, Snyk | [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md) |
| **B — PR AI review** | CodeRabbit, Qodo Merge, Claude Review, Gitar, Greptile | [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md) |
| **C — IDE / agent security** | Cursor Security, Copilot, Windsurf-class | [NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md](NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md) |
| **D — Venruk intelligence-only** | *(no external peer)* | Phase 5–6 + Gen roadmap |

### Metric categories (rows)

1. **Native scan engine** — rule families, recall, FP, GATE-NE1  
2. **Reachability & evidence** — path attach %, EvidenceBadge, analysis_complete  
3. **AI & agent trust** — CC-AI-*, runtime guard, scan bridge  
4. **API & auth** — CC-AUTH, CC-API, CC-DELTA  
5. **Supply chain** — SCA, SBOM, secrets, compose  
6. **Quality & architecture** — debt, drift, diagrams, graph  
7. **PR & CI experience** — review UX, verified fix, delta gates  
8. **Fleet & governance** — policy, procurement, compliance exports  
9. **Platform intelligence** — workspace, brief, decision pipeline, memory  
10. **Performance & scale** — monorepo SLA, fleet 2000+, incremental cache  
11. **Deployment & lock-in** — air-gap, multi-SCM, compose-not-replace  
12. **Honesty & certification** — published benchmarks, RC scores, evidence JSON  

### Column schema

| Column | Meaning |
|---|---|
| **Venruk NE-8** | Launch-certified state |
| **Each competitor** | ✅ / 🟡 / ❌ / ⭐ |
| **Evidence** | Link to test, gate, or JSON artifact |
| **Moat class** | `Unique` / `Parity` / `Honest gap` / `Post-NE track` |

### Venruk-only rows (expected ⭐ Unique at NE-8)

- Multi-engine correlation + dedup  
- CC-DELTA PR auth surface gate  
- CC-AI deterministic agent-trust SAST  
- Reachability-ranked CRITICAL findings  
- Procurement 97.92 + Phase 6 governance packs  
- Decision pipeline Detect→Correlate→Reason→Verify→PR  
- GATE-NE1 published 100+ corpus  
- Fleet policy at org scale (P6-2/3)  

### NE-8 certification gates for master matrix

| Gate | Requirement |
|---|---|
| **MX-G1** | All Set A rows populated with evidence |
| **MX-G2** | All Set B rows populated (AI review competitors) |
| **MX-G3** | Set C Cursor/GHAS rows reconciled |
| **MX-G4** | Every ⭐ row has `native_engine/evidence/` or platform evidence link |
| **MX-G5** | Every `Honest gap` row has owner sprint or post-NE track |
| **MX-G6** | Sales PDF / one-pager exported from matrix |
| **MX-G7** | Competitive honesty audit PASS (no inflated ⭐) |

### Evidence artifacts (NE-8)

```
docs/vision/MASTER_VENRUK_COMPETITIVE_MATRIX.md          ← final
docs/architecture/03-integration/native_engine/evidence/ne-8-competitive-audit.json
docs/enterprise/VERIFIED_FIX_GATE.md
docs/enterprise/AI_REVIEW_PARITY_VS_CLAUDE_CODERABBIT.md
docs/enterprise/GREPTILE_ARCHITECTURE_PARITY.md
docs/enterprise/compose-packs/test-gap-coverage.yaml
```

---

## Preview scorecard (planning — not certified)

| Lens | Venruk Now | Venruk NE-8 | Best single competitor |
|---|---:|---:|---|
| Native security engine | 5.8/10 | **8.5/10** | SonarQube ~8 |
| PR AI review lane | 6/10 | **7.5/10** | Claude Review ~8 |
| Platform / intelligence | **7.9/10** | **9/10** | *(no peer)* |
| **Combined “product from future”** | **7.2/10** | **8.7/10** | Fragmented best-of-breed ~7 |

**Headline for NE-8 launch:** Venruk is the **only** row that merges Set A + B + C + D — competitors win **lanes**; Venruk wins **the system**.

---

## Related

- [NATIVE_ENGINE_SPRINT_PLAN.md](../architecture/03-integration/native_engine/NATIVE_ENGINE_SPRINT_PLAN.md) — Appendix B  
- [NATIVE_ENGINE_LAUNCH_BRIEF.md](NATIVE_ENGINE_LAUNCH_BRIEF.md)

---

*Outline v1.0 — master matrix populated at NE-8 only*
