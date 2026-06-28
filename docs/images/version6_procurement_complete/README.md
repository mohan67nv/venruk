# Version 6 — Procurement Complete Architecture (P6-13 initial)

**Sprint:** P6-13 (2026-07-01)  
**Final refresh:** P6-18 sign-off  
**Prior version:** [version7_2031_rc_architecture](../version7_2031_rc_architecture/)

## Diagrams

| File | Description |
|---|---|
| [01-procurement-complete-stack.mmd](01-procurement-complete-stack.mmd) | Phase 6 procurement stack — scale, trust, marketplace, 2031 GA |
| [02-2031-demo-flow.mmd](02-2031-demo-flow.mmd) | F500 demo flow — adaptive, watch, memory, threat, marketplace |

Render SVG:

```bash
cd docs/images/version6_procurement_complete/
export PUPPETEER_EXECUTABLE_PATH="$HOME/.cache/puppeteer/chrome-headless-shell/linux-131.0.6778.204/chrome-headless-shell-linux64/chrome-headless-shell"
mmdc -c ../version4_gen4_freeze_phase34_complete/mermaid-config.json \
  -p ../version1_tier1_nervous_system_wiring/puppeteer-config.json \
  -i 01-procurement-complete-stack.mmd -o 01-procurement-complete-stack.svg
mmdc -c ../version4_gen4_freeze_phase34_complete/mermaid-config.json \
  -p ../version1_tier1_nervous_system_wiring/puppeteer-config.json \
  -i 02-2031-demo-flow.mmd -o 02-2031-demo-flow.svg
```

## Scope

Initial procurement-complete diagrams for P6-13 integration hardening. P6-18 adds final RC certification overlays.
