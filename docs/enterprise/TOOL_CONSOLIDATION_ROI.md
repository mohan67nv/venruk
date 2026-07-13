# Tool consolidation ROI worksheet — ENT-SG-2 / ES12

**Purpose:** Quantify "yet another tool" fatigue vs unified intelligence ROI.

## Current state (customer fills in)

| Tool | Annual cost | Primary use | Overlap with Venruk |
|---|---:|---|---|
| SonarQube | $ | Quality + security | High |
| Snyk | $ | Dependencies | Partial |
| CodeQL | $ | SAST depth | Composed via `--with` |
| Spreadsheet EM reviews | $ | Quarterly health | Replaced by dashboard |
| **Total** | $ | | |

## Venruk replaces / composes

| Capability | Venruk | Keep separate tool? |
|---|---|---|
| Unified CTO score + workspace | ✅ Native | — |
| Reachability + attack paths | ✅ Native | Rarely in point tools |
| Fleet + org memory | ✅ Native (growing) | — |
| Deep single-language SAST | Composed | Often keep CodeQL/Sonar |
| Container/IaC scan | Composed | Often keep Trivy |

## ROI formula (simplified)

```
Annual savings = (tools retired × cost) + (EM review hours saved × loaded rate)
Annual cost = Venruk tier + integration effort
ROI = (savings - cost) / cost × 100%
```

## POC proof points (90-day)

| Metric | Target | Evidence |
|---|---|---|
| PR review time on security | −30% | Pilot metrics JSON |
| Tools in critical path | −1 minimum | Customer attestation |
| Quarterly manual review | Eliminated | EM sign-off |

## Sales talk track

Lead with **composition + consolidation of review surface**, not "replace Sonar." Aligns with [COMPOSE_NOT_REPLACE.md](./sales/COMPOSE_NOT_REPLACE.md).
