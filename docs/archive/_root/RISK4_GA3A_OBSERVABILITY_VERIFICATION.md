# Principal Architect Verification — Risk 4: GA-3A Observability Field Persistence

**Date:** 2026-06-24
**Reviewer:** Principal Architect (deep trace)
**Source finding:** [Fortune 500 Challenge Review](FORTUNE500_CHALLENGE_REVIEW.md) — Risk 4
**Classification confirmed:** V1 Should Fix (`limits_hit`, `finding_diagnostics`); V1.1 (ghost/alias IDs, global unresolved calls)

---

## Summary

The Fortune 500 Challenge Review finding is **factually correct**. `_build_attack_path_block()` is a strict whitelist that drops all GA-3A observability fields at persistence. Verdict soundness is directly compromised: UNREACHABLE / HIGH can appear in persisted findings that were produced by path-budget exhaustion, with no downstream consumer — SARIF, dashboard, JSON report, or CLI — able to detect this. The fix is small, additive, and non-breaking.

---

## Data Flow Trace

```
ReachabilityAnalyzer.analyze_all()
  Sets on ReachabilityReport (in-memory only):
    limits_hit                (reachability_analyzer.py:296–305)
    entrypoints_skipped       (reachability_analyzer.py:179)
    finding_diagnostics       (reachability_analyzer.py:256)
    ghost_entrypoint_ids      (reachability_analyzer.py:330)
    ambiguous_alias_ids       (reachability_analyzer.py:331–332)
    unresolved_calls (list)   (reachability_analyzer.py:307–327)
          ↓
RiskStage → context.reachability_report  (in-memory, not persisted)
          ↓
_build_attack_path_block()               ← STRICT WHITELIST — scan_service.py:188–198
  Persists:
    schema_version, entrypoints[], attack_paths[],
    finding_meta, stats{counts}, node_locations
  DROPS all six GA-3A observability targets
          ↓
ScanResult.metadata["attack_paths"]      — attack_paths.v1 block
          ↓
AttackPathsBlock loader                  — mirrors same whitelist (attack_path_loader.py:86–91, 169–197)
          ↓
SARIF (sarif.py:289–296)                 — consumes only path nodes + locations
          ↓
CLI attack_path.py:157–168               — reads live last_context (re-scan), not persisted block
                                           partial: shows finding_diagnostics from memory only
```

---

## Persisted Fields Table (`attack_paths.v1`)

| Field | Source | Persisted | Evidence |
|---|---|---|---|
| `schema_version` | hardcoded | ✅ | `scan_service.py:189` |
| `entrypoints[]` | `report.entrypoints` (truncated to `max_entrypoints_bfs`) | ✅ (truncated, silently) | `scan_service.py:190`; truncation `reachability_analyzer.py:179–180` |
| `entrypoints[].{id,node_id,kind,source,confidence,evidence,aliases}` | `Entrypoint.to_dict()` | ✅ | `reachability_models.py:394–400` |
| `attack_paths[]` | enriched `context.attack_paths` (REACHABLE only) | ✅ | `scan_service.py:191` |
| `attack_paths[].{id,finding_id,entrypoint_id,path,edges,confidence,length,explain,unresolved_calls_near_path,created_by,evidence}` | `AttackPath.to_dict()` | ✅ | `reachability_models.py:501–516` |
| `finding_meta.{fid}.{status,confidence,entrypoint_ids,attack_path_ids,unresolved_call_count,analysis_version}` | `ReachabilityMeta.to_dict()` | ✅ | `reachability_models.py:614–617` |
| `stats.{entrypoints,attack_paths,findings_*,unresolved_calls}` | `report.stats` | ✅ counts only | `reachability_models.py:832–838` |
| `node_locations.{node_id}.{file_path,start_line,end_line}` | `_extract_node_locations()` | ✅ | `scan_service.py:118–122, 197` |

---

## Lost Fields Table

| Field | Where Set | Drop Point | Downstream Impact |
|---|---|---|---|
| **`limits_hit`** (`max_total_attack_paths_hit`, `max_paths_per_finding_hit`, `max_entrypoints_bfs_hit`) | `reachability_analyzer.py:296–305` | `_build_attack_path_block()` `scan_service.py:188–198` | Persisted `finding_meta` carries verdicts without any flag that analysis was truncated. UNREACHABLE/HIGH verdicts may be artefacts of path-budget exhaustion, undetectable by any downstream consumer. |
| **`entrypoints_skipped`** (count, inside `limits_hit`) | `reachability_analyzer.py:179`, `302–304` | Same | Number of dropped entrypoints invisible in persisted artifact. Persisted `entrypoints[]` array is silently shorter than actual set with no truncation marker. |
| **`finding_diagnostics`** (per-finding: `depth_limit_hit`, `hard_gaps_in_scope`, `ghost_entrypoints_skipped`, etc.) | `reachability_analyzer.py:256`, built `788–801` | Same | UNKNOWN-verdict findings lose diagnostic reason post-scan. CLI shows this live from `last_context` but unavailable to any consumer loading persisted metadata. |
| **`ghost_entrypoint_ids`** (set) | `reachability_analyzer.py:330` | Same | Ghost EPs excluded from BFS proof silently. Persisted analysis appears fully covered but was not. |
| **`ambiguous_alias_ids`** (set) | `reachability_analyzer.py:331–332` | Same | Alias-collision downgrades invisible post-scan. Cannot audit RESOLVED→AMBIGUOUS regressions across releases. |
| **`unresolved_calls`** (full list, per call-site) | `reachability_analyzer.py:307–327` | Full list dropped; `stats.unresolved_calls` count survives | Call-site diagnostics (caller, callee, reason, line) unreplayable from ScanResult. Per-path subset (`unresolved_calls_near_path`) survives only on REACHABLE paths. |

---

## Per-Field Checklist

### `limits_hit`

| Stage | Present? | Evidence |
|---|---|---|
| `ReachabilityReport` | ✅ | `reachability_analyzer.py:296–305` |
| `_build_attack_path_block()` output | ❌ | `scan_service.py:188–198` |
| `AttackPathsBlock` dataclass | ❌ | `attack_path_loader.py:86–91` |
| `attack_paths.v1` JSON schema | ❌ | `scan_service.py:149–157` |
| SARIF codeFlows | ❌ | `sarif.py:289–296, 345–377` |
| CLI `attack-path run` | ❌ | `attack_path.py` (no reference) |

### `entrypoints_skipped` (inside `limits_hit`)

| Stage | Present? | Evidence |
|---|---|---|
| `ReachabilityReport` | ✅ | `reachability_analyzer.py:179`, `302–304` |
| `_build_attack_path_block()` output | ❌ | Dropped with `limits_hit` |
| All downstream | ❌ | — |

### `finding_diagnostics`

| Stage | Present? | Evidence |
|---|---|---|
| `ReachabilityReport` | ✅ | `reachability_analyzer.py:256` |
| `_build_attack_path_block()` output | ❌ | `scan_service.py:188–198` |
| CLI `attack-path run` | **Partial (live only)** | `attack_path.py:157–168` (hard/soft gaps, depth limit from `last_context`) |
| All other downstream | ❌ | — |

### `ghost_entrypoint_ids`

| Stage | Present? | Evidence |
|---|---|---|
| `ReachabilityReport` | ✅ | `reachability_analyzer.py:330` |
| All downstream | ❌ | — |

### `ambiguous_alias_ids`

| Stage | Present? | Evidence |
|---|---|---|
| `ReachabilityReport` | ✅ | `reachability_analyzer.py:331–332` |
| All downstream | ❌ | — |

### `unresolved_calls` (global list)

| Stage | Present? | Evidence |
|---|---|---|
| `ReachabilityReport` | ✅ (full list) | `reachability_analyzer.py:307–327` |
| `stats.unresolved_calls` | ✅ (count only) | `reachability_models.py:834` |
| Per-path `unresolved_calls_near_path` | ✅ (REACHABLE paths only) | `reachability_models.py:509–511`; `attack_path_builder.py:243–252` |
| Full list in all downstream | ❌ | — |

---

## Risk Assessment

### Can loss of `limits_hit` cause false UNREACHABLE verdicts?

**Yes — confirmed in three independent code paths.**

**Scenario A — `max_total_attack_paths` exhaustion → false UNREACHABLE**

When the global path budget hits zero (`reachability_analyzer.py:248–249`), `per_finding_cap = 0`. The path loop breaks before consulting BFS cache (`852–854`), `best_path_info` stays `None`. The verdict matrix (`897–920`) evaluates gap/depth heuristics and can produce **UNREACHABLE / HIGH** for a finding that is actually reachable — because the path simply exceeded the budget. `limits_hit.max_total_attack_paths_hit = True` (`298–299`) is set in memory but not persisted.

**Scenario B — `max_entrypoints_bfs` silently drops entrypoints → false UNREACHABLE**

At construction (`reachability_analyzer.py:179–180`), BFS is never initialised from skipped entrypoints. A finding reachable exclusively through a dropped entrypoint receives **UNREACHABLE / HIGH** with no record that its covering entrypoint was never analysed. The persisted `entrypoints[]` array is silently shorter — nothing marks it as truncated.

**Scenario C — `depth_limit_hit` in `finding_diagnostics` forces UNKNOWN**

`depth_limit_hit` forces **UNKNOWN** (`904–906`). That diagnostic is available in memory and is used by the CLI no-path panel, but is not in `attack_paths.v1`. A consumer loading a saved scan cannot distinguish depth-truncated UNKNOWN from alias-collision UNKNOWN or genuinely-unresolvable UNKNOWN.

### User-visible vs Internal

| Surface | GA-3A field visibility |
|---|---|
| **Live CLI during scan** | Partial — `finding_diagnostics` gaps/depth shown; `limits_hit`, ghost IDs, alias IDs not shown |
| **Persisted ScanResult / JSON report** | **None** — all six fields absent |
| **SARIF / GitHub codeFlows** | **None** |
| **Dashboard** | **None** |
| **Runtime logs** | Warnings at `reachability_analyzer.py:273–278, 283–294` — ops-visible only, not in scan artifact |

---

## Classification

| Field / Issue | Classification | Justification |
|---|---|---|
| **`limits_hit` not persisted** | **V1 Should Fix** | Guardrail truncation directly affects verdict soundness. UNREACHABLE/HIGH produced by path-budget exhaustion is indistinguishable from genuine UNREACHABLE in persisted artifacts. Field exists and is serializable today — omission from `_build_attack_path_block()` is one line. |
| **`entrypoints_skipped`** (part of `limits_hit`) | **V1 Should Fix** (same fix) | Inseparable from `limits_hit`. Persisted `entrypoints[]` is silently shorter than the actual detected set with no truncation marker. |
| **`finding_diagnostics` not persisted** | **V1 Should Fix** | CLI already depends on it. Required to distinguish UNKNOWN subtypes post-scan. Losing it makes saved scans undebuggable for triage workflows. |
| **`ghost_entrypoint_ids` / `ambiguous_alias_ids`** | **V1.1** | Verdict logic partially compensates (ghosts excluded from proof, aliases downgraded) — no immediate false verdict, but post-scan reproducibility and audit regression tracking breaks. |
| **Global `unresolved_calls[]` full list** | **V1.1** | Count survives in `stats`; per-path subset survives on REACHABLE findings. Full list needed only for UNREACHABLE/UNKNOWN call-site forensics. |
| **SARIF omission** | **V2** | No standard SARIF 2.1.0 slot; `properties` extension is the correct vehicle. Not a correctness issue in SARIF itself. |
| **CLI reads live context, not persisted block** | **V1.1** | Masks the gap during development; tracked independently as RC1 audit V1-5. |

**Note on Fortune 500 "RC1 Blocker" classification:** Correct only for compliance-grade deployments where UNREACHABLE verdicts are used as policy gates in regulated pipelines (SOC 2, MaRisk, ISO 27001). For developer/CI RC1 the classification is **V1 Should Fix**.

---

## Recommended Fix Strategy

**Single change covers all three V1 Should Fix items:**

Extend `_build_attack_path_block()` in `scan_service.py` with three additive fields:

```python
"limits_hit": report.limits_hit or {},
"finding_diagnostics": {
    fid: diag.to_dict()
    for fid, diag in report.finding_diagnostics.items()
},
"analysis_complete": not bool(report.limits_hit),
```

- `report.limits_hit` is a plain `dict` — already serializable (`reachability_analyzer.py:296–305`).
- `FindingDiagnostics.to_dict()` exists at `reachability_models.py:788–801`.
- Additive extension — old `attack_paths.v1` blocks without these keys remain valid; loader returns `{}` for missing fields via `dict.get()`.
- `analysis_complete` is a boolean convenience field for CI policy gates.

**V1.1 follow-on:** Add `ghost_entrypoint_ids`, `ambiguous_alias_ids`, and the global `unresolved_calls[]` list to the same block.
