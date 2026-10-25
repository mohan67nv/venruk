# File Decomposition Plan — Sprint 11 Phase 11.9

**Audit date:** 2026-07-05  
**Status:** Identify only — refactoring executes in Sprint 11 Phase 11.9

---

## `src/venruk/intelligence/fix_agent.py` (1204 lines)

| Extract | Target module | Rationale |
|---------|---------------|-----------|
| `FixPlan`, `FixCandidate`, `FixHint`, `FixPriority` | `intelligence/fix_agent/models.py` | Pure data contracts |
| `FixAgentBuilder` | `intelligence/fix_agent/builder.py` | Core orchestration class |
| `_generate_fix_hints`, `_build_rationale` | `intelligence/fix_agent/hints.py` | Hint generation helpers |

---

## `src/venruk/intelligence/copilot_context.py` (1171 lines)

| Extract | Target module | Rationale |
|---------|---------------|-----------|
| `CopilotContext`, `CopilotQuestion`, `CopilotContextSummary` | `intelligence/copilot_context/models.py` | Context dataclasses |
| `CopilotContextBuilder` | `intelligence/copilot_context/builder.py` | Builder orchestration |
| `_questions_for_finding`, `_questions_for_attack_path` | `intelligence/copilot_context/questions.py` | Question generators |

---

## `src/venruk/intelligence/reachability_analyzer.py` (1039 lines)

| Extract | Target module | Rationale |
|---------|---------------|-----------|
| `ReachabilityAnalyzer` | `intelligence/reachability/analyzer.py` | Main analyzer class |
| `_CallEdge`, `_PathInfo` | `intelligence/reachability/models.py` | Internal graph models |
| Path scoring / BFS helpers (module-level after line 140) | `intelligence/reachability/graph_walk.py` | Graph traversal logic |

---

## `src/venruk/dashboard/v1_routes.py` (1036 lines)

| Route group | Target module | Routes |
|-------------|---------------|--------|
| Workspace | `dashboard/routes/workspace_routes.py` | intent, personalization, compose, navigation, search, decisions, view |
| OS | `dashboard/routes/os_routes.py` | `/v1/api/os/*` |
| Enterprise | `dashboard/routes/enterprise_routes.py` | `/v1/api/enterprise/*` |
| Product | `dashboard/routes/product_routes.py` | `/v1/api/product/*` |
| Export | `dashboard/routes/export_routes.py` | report/export |

`v1_routes.py` becomes `register_v1_routes()` that includes sub-routers.

---

## `src/venruk/projections/batch_a.py` (920 lines)

| Extract | Target module | Rationale |
|---------|---------------|-----------|
| `_engineering_brief_payload`, `_rule_based_brief_payload` | `projections/widgets/batch_a/engineering_brief.py` | Brief widget SSOT |
| `build_engineering_widgets_from_projection` | `projections/widgets/batch_a/engineering.py` | Engineering hero widgets |
| `build_security_widgets_from_projection` | `projections/widgets/batch_a/security.py` | Security widgets |

`batch_a.py` retains catalog slugs and re-exports for backward compatibility.
