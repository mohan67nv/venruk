# Native Engine Program — Index

**Program:** NE-1 … NE-8 (16 weeks to launch)  
**Goal:** Native scan engine **8.5/10** — trustable, AI-native, faster than point scanners on *decision quality*

---

## Documents

| Document | Purpose |
|---|---|
| [NATIVE_ENGINE_SPRINT_PLAN.md](NATIVE_ENGINE_SPRINT_PLAN.md) | **Implementation sprints** NE-1…NE-8 |
| [NATIVE_ENGINE_2031_BLUEPRINT.md](NATIVE_ENGINE_2031_BLUEPRINT.md) | Architecture freeze (NE-1 ✅) |
| [NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md](../../vision/NATIVE_ENGINE_2031_ASSESSMENT_VS_CURSOR_GHAS.md) | Gap analysis vs Cursor + GHAS |
| [NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md](NATIVE_ENGINE_MARKET_BENCHMARK_MATRIX.md) | SonarQube + GHAS/Semgrep/Veracode/Checkmarx/Snyk |
| [NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md](NATIVE_ENGINE_AI_REVIEW_COMPETITOR_MATRIX.md) | CodeRabbit, Qodo, Claude, Gitar, Greptile |
| [MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md](../../vision/MASTER_VENRUK_COMPETITIVE_MATRIX_OUTLINE.md) | NE-8 master comparison (all vendors) |

---

## Sprint map (quick reference)

| Sprint | Focus | Cursor gap closed |
|---|---|---|
| **NE-1** | Blueprint + corpus 40 + CC-HDR | Injection extend, benchmark honesty |
| **NE-2** | `CC-AUTH-*` | Authentication & Authorization ✅ |
| **NE-3** | `CC-API-*` + delta PR gate | API Security + RPC Privilege ✅ |
| **NE-4** | `CC-AI-*` ⭐ | AI & Agent Trust — **unique** |
| **NE-5** | `CC-PRV-*` + `CC-LOGIC-*` | Privacy ✅, Logic 🟡 |
| **NE-6** | `CC-INFRA-*` | Infrastructure ✅ |
| **NE-7** | GATE-NE1 (100+ corpus) | Benchmark certification |
| **NE-8** | Launch RC + **MASTER_VENRUK_COMPETITIVE_MATRIX** | All vendors + Sonar set |

---

## Rule families (new)

`CC-AUTH` · `CC-API` · `CC-DELTA` · `CC-AI` · `CC-PRV` · `CC-LOGIC` · `CC-INFRA` · `CC-HDR`

---

## Start criteria

- ✅ Phase 6 complete (P6-18)
- ✅ MP6 maintenance + GTM scale-out (MP6-4)
- ✅ NE-1 blueprint freeze + corpus v5
- 🔜 NE-2 `CC-AUTH-*`
