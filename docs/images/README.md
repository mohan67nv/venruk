# Venruk Architecture Diagrams — Versioned Sprint History

Each folder is an **architectural upgrade** over the previous version. Use alongside [BUILD_STATUS_GAP_MATRIX.md](../architecture/00-platform/BUILD_STATUS_GAP_MATRIX.md) — update both after every implementation sprint.

## Version folders

| Folder | Sprint | Scope |
|---|---|---|
| [version1_tier1_nervous_system_wiring](version1_tier1_nervous_system_wiring/) | Sprint 1 | Phase 0–2: orchestrator, store wiring, trust CLI, MCP, dashboard sync |
| [version2_phase3_4_gen4_gen5_saas](version2_phase3_4_gen4_gen5_saas/) | Sprint 2 | Phase 3–4 **spike** (pre-freeze — gap audit required) |
| [version2b_ga10_architecture_freeze](version2b_ga10_architecture_freeze/) | Sprint 2b | **GA-10 v2.0 frozen architecture (GDL Phase 1)** |
| [version3_gen4_implementation_complete](version3_gen4_implementation_complete/) | Sprint 3 | Gen4 v2.0 pipeline implementation |
| [version4_gen4_freeze_phase34_complete](version4_gen4_freeze_phase34_complete/) | Sprint 4 | Gen4 freeze, PR copilot, RLS, Jira, SSO pilot |
| [planning_phase5_6](planning_phase5_6/) | Planning | Phase 5–6 + Gen1–3 wiring sprint diagrams (`.mmd` only — no implementation) |
| [version5_face_redemption](version5_face_redemption/) | Face redemption | Full-stack Face + Foundation + 2031 workflow |
| [version6_face_ux_workflow](version6_face_ux_workflow/) | Face S5–S6 | Web console UX: entry, sidebar, profile/density, widget batches, shell layout |
| `version7_*` | Future | Phase 6: scale, marketplace, procurement-complete |

## Render SVG

```bash
cd docs/images/versionN_.../
PUPPETEER_EXECUTABLE_PATH="$(find $TMPDIR -name chrome-headless-shell -type f 2>/dev/null | head -1)" \
  mmdc -p ../version1_tier1_nervous_system_wiring/puppeteer-config.json -i file.mmd -o file.svg
```

Or use [Mermaid Live Editor](https://mermaid.live).

## Naming convention

`version{N}_{short_feature_theme}/` — e.g. `version2_phase3_4_gen4_gen5_saas`
