# Venruk Architecture Diagrams — Versioned Sprint History

Each folder is an **architectural upgrade** over the previous version. Use alongside [BUILD_STATUS_GAP_MATRIX.md](../architecture/BUILD_STATUS_GAP_MATRIX.md) — update both after every implementation sprint.

## Version folders

| Folder | Sprint | Scope |
|---|---|---|
| [version1_tier1_nervous_system_wiring](version1_tier1_nervous_system_wiring/) | Sprint 1 | Phase 0–2: orchestrator, store wiring, trust CLI, MCP, dashboard sync |
| [version2_phase3_4_gen4_gen5_saas](version2_phase3_4_gen4_gen5_saas/) | Sprint 2 | Phase 3–4: GA-10C/D, TF-4/5, Gen5 autonomous, SaaS control plane |
| `version3_*` | Future | Phase 5: IDE, GitHub App, runtime bridge, specialist parity |
| `version4_*` | Future | Phase 6: scale, marketplace, procurement-complete |

## Render SVG

```bash
cd docs/images/versionN_.../
PUPPETEER_EXECUTABLE_PATH="$(find $TMPDIR -name chrome-headless-shell -type f 2>/dev/null | head -1)" \
  mmdc -p ../version1_tier1_nervous_system_wiring/puppeteer-config.json -i file.mmd -o file.svg
```

Or use [Mermaid Live Editor](https://mermaid.live).

## Naming convention

`version{N}_{short_feature_theme}/` — e.g. `version2_phase3_4_gen4_gen5_saas`
