# Dashboard Platform

**Wave:** Phase 5 Wave B  
**Module:** `venruk.dashboard` + `venruk.workspace`

---

## Architecture

```
Dashboard API
    ↓
EngineeringWorkspace
    ↓
Review → Governance → Specialist → Scan (composition)
```

Dashboard endpoints **never call Scanner directly**.

---

## Dashboard kinds

| Kind | Audience | Key widgets |
|---|---|---|
| `executive` | CTO / VP Eng | CTO score, portfolio, fleet size |
| `engineering` | Engineers | Findings, recommendations, review status |
| `security` | Security | Critical/high counts, blocked policies |
| `platform` | Platform Eng | Specialist runs, rule packs, policies |
| `fleet` | Org admin | Repo health, trends, governance stats |
| `repository` | Repo owners | Scan grade, health, review ID |

---

## API endpoints

| Endpoint | Description |
|---|---|
| `GET /api/workspace` | Full workspace snapshot |
| `GET /api/workspace/dashboard/{kind}` | Single dashboard view |
| `GET /api/workspace/dashboards` | List dashboard kinds |
| `GET /api/fleet` | Fleet health (Gen2 composition) |

Legacy `/api/findings` and `/api/metrics` remain for backward compatibility.

---

*Phase 5 Wave B — Dashboard Platform*
