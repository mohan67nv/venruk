# Learning cold-start expectations — ENT-MJ-5 / ES12

**Finding:** Learning / org memory value delayed until sufficient scan history.

## Minimum data for meaningful learning

| Signal | Minimum scans | Notes |
|---|---:|---|
| Trend detection | 10 | Per-repo weekly scans |
| Org recommendations | 30 | Cross-repo federation |
| Copilot citation quality | 5 | With reachability context |

## POC messaging (honest UX)

Tell design partners:

> Venruk learning and org memory improve over **30+ scans** across connected repos. Week 1–4 value comes from **unified workspace, reachability, and PR gates** — not full org AI memory.

## Dashboard labeling

Learning widgets show `insufficient_data` until thresholds met (do not imply zero findings = healthy org).

## Related

- [POC_PLAYBOOK.md](./POC_PLAYBOOK.md) day-30 kill switch
- `src/venruk/learning/` — experimental until Phase 6 clearance
