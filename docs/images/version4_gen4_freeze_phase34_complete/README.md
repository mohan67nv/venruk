# Version 4 — Gen4 Freeze + Phase 3–4 Complete

**Sprint:** 4 (2026-06-26)  
**Prior version:** [version3_gen4_implementation_complete](../version3_gen4_implementation_complete/)

## Diagrams

| File | Description |
|---|---|
| [01-full-stack-architectural-workflow.mmd](01-full-stack-architectural-workflow.mmd) | Full EIP stack — top-down flow, Gen1/2/3/4/5 separate, color-coded layers |
| [01-full-stack-architectural-workflow.svg](01-full-stack-architectural-workflow.svg) | Rendered SVG |
| [01-full-stack-architectural-workflow.png](01-full-stack-architectural-workflow.png) | PNG fallback for IDE viewers |
| [02-gen4-v2-frozen-pipeline.mmd](02-gen4-v2-frozen-pipeline.mmd) | GA-10 v2.0 pipeline with integrations |
| [03-phase-completion-roadmap.mmd](03-phase-completion-roadmap.mmd) | Phase 0–6 completion bars |
| [04-gap-matrix-visual.mmd](04-gap-matrix-visual.mmd) | Living gap matrix snapshot |
| [05-pr-copilot-sequence.mmd](05-pr-copilot-sequence.mmd) | PR copilot PR_COMMENT flow |

Render SVG (uses `mermaid-config.json` for readable labels):

```bash
cd docs/images/version4_gen4_freeze_phase34_complete/
export PUPPETEER_EXECUTABLE_PATH="$HOME/.cache/puppeteer/chrome-headless-shell/linux-131.0.6778.204/chrome-headless-shell-linux64/chrome-headless-shell"
mmdc -c mermaid-config.json -p ../version1_tier1_nervous_system_wiring/puppeteer-config.json \
  -i 01-full-stack-architectural-workflow.mmd -o 01-full-stack-architectural-workflow.svg
```

**Diagram notes:** Top-down flow like version1 — Users → Surface → Orchestration → Write → Gen1 → Gen2 → Gen3 → Enterprise → Gen4 → Gen5 → SaaS → Parity. Trust uses dotted lines to Store/API. Solid arrows = primary flow.
