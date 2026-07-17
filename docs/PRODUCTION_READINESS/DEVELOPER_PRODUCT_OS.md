# Developer Product OS (DPO)
## Post-GA Product Track — Greenfield SaaS & Solo Founder Guidance

Version: 1.0  
Status: **PLANNED** — post-GA only (after P-10)  
Owner: Product / Platform Engineering  
Classification: Product Strategy → Execution  
Date: 2026-07-17  

**Authority:** Scheduled in [99_MASTER_PRODUCTION_SPRINT_PLAN.md](./99_MASTER_PRODUCTION_SPRINT_PLAN.md) as **G-26 / DPO-01…DPO-11**. Not GA-blocking.

---

## Purpose

Help developers who start with **ideas and prompts** — not frozen architecture — avoid drift, orphan debt, and “what do we build next?” paralysis.

Venruk already dogfoods this on itself:

| Venruk artifact | DPO generalizes to any customer repo |
|-----------------|--------------------------------------|
| VPAS + architecture freeze | `venruk architecture freeze` → Authority Stack + ADRs |
| `BUILD_STATUS_GAP_MATRIX.md` | `venruk product gaps` → SaaS baseline gap catalog |
| `99_MASTER_PRODUCTION_SPRINT_PLAN.md` | `venruk plan generate` → sprint plan from gaps |
| `MOCK_REGISTRY.json` | `venruk registry from-image` → UI surface registry |
| EKPP blueprints / passport | `venruk onboard` *(exists)* |
| ImportGraph + policy | `venruk drift check` |
| Engineering memory / timeline | `venruk memory surprises` |

**External reference pack:** The [Moolox](https://github.com/mohan67nv/moolox) venture documentation (~52 files, 0% code before MEP) validates this multi-document approach. Venruk adopts **patterns**, not copies.

---

## Moolox patterns worth productizing (DPO source material)

| Moolox artifact | Quality | Venruk DPO mapping |
|-----------------|---------|-------------------|
| **Founder Research Bible** (4 parts) | Competitors, JTBD, RICE, moat | **DPO-02** `venruk analyze market` |
| **CTO Architecture Review** (7 parts) | Prune vs preserve, 10 pre-conditions | **DPO-03** Authority Stack + **DPO-04** drift |
| **Master Feature Registry** | 112 features × 16 fields | **DPO-01** baseline catalog + **DPO-05** gap/plan |
| **Master Execution Plan** (8 docs) | Sprint 0–12, DAG, progress tracker | **DPO-05** `venruk plan generate` |
| **Product Bible V2** | 22 screens, golden path | **DPO-06** registry + Day-One journey template |
| **Engineering Bible** | Stack, API, DB | **DPO-07** cookbook + **DPO-08** structure |
| **Authority Stack** *(recommended add)* | Resolves CTO vs Registry conflict | **DPO-03** template shipped to every customer |

**Lesson from Moolox:** Split large AI outputs into **indexed parts** with a single **MEP hub** — same reason Venruk uses P-00…P-10 folders instead of one megadoc.

---

## DPO deliverable index (DPO-01 … DPO-11)

| ID | Name | CLI |
|----|------|-----|
| DPO-01 | SaaS baseline gap catalog | `venruk product gaps` |
| DPO-02 | Market + competitor analysis | `venruk analyze market` |
| DPO-03 | Architecture freeze pack | `venruk architecture freeze` |
| DPO-04 | Drift detector | `venruk drift check` |
| DPO-05 | Gap matrix + sprint plan generator | `venruk plan generate` |
| DPO-06 | Mock → registry pipeline | `venruk registry from-image` |
| DPO-07 | Integration cookbook | `venruk cookbook` |
| DPO-08 | Project structure generator (high + low level) | `venruk structure suggest` · `venruk structure init` |
| DPO-09 | Program document metadata standard | `venruk docs lint` · `venruk docs header --fix` |
| DPO-10 | Engineering memory surprises | `venruk memory surprises` |
| DPO-11 | Install welcome experience | `venruk welcome` (first-run auto) |

**Umbrella command (post-GA):** `venruk product init [PATH]` — runs DPO-01 → DPO-03 → DPO-05 in sequence for greenfield repos.

---

## DPO-08 — Project structure generator (detail)

Two outputs, one command family:

### High-level (architecture map)

- Layers: presentation, API/BFF, domain, persistence, integrations
- Module boundaries and allowed import directions
- Mermaid diagram → `.venruk/knowledge/structure-topology.mmd`

### Low-level (folder tree)

- Suggested packages (`src/`, `apps/`, `packages/` for monorepo)
- Test layout, config files, CI stubs
- **`venruk structure init --apply`** writes only after explicit flag; default is dry-run diff

**Profiles:** `saas` · `lib` · `monorepo` · `api-only` — detected from stack fingerprint or `--profile`.

---

## DPO-09 — Program document metadata standard

Every program `.md` under `docs/PRODUCTION_READINESS/` (and customer `.venruk/docs/program/`) SHOULD include:

```markdown
# Document Title

Version: x.y
Status: DRAFT | ACTIVE | FROZEN | ARCHIVED
Owner: Team or role
Author: Name or agent run id
Description: One sentence — what this doc governs
Classification: Production Execution | Product Strategy | Architecture
Date: YYYY-MM-DD
Updated: YYYY-MM-DD — change summary
```

**Validation:** `venruk docs lint` fails CI if required fields missing on tracked program paths.

---

## DPO-10 — Engineering memory surprises

**Premise:** Venruk persists scan snapshots, findings resolution, passport timeline, and learning outcomes. If the customer has not changed systems materially, Venruk can recall **what changed 30 / 365 / 730 days ago**.

**Surprise types (opt-in `product.memory.delight` flag):**

| Trigger | Surface | Example copy |
|---------|---------|----------------|
| Finding fixed ≥1y ago, same file touched | Dashboard toast | “One year ago you eliminated a critical in `auth.py` — still clean.” |
| Grade improved since first scan | CLI / dashboard | “Venruk remembers: you went from C → A in 8 months.” |
| First scan anniversary | Email / toast | “Engineering Wrapped preview — your year in one page.” |

**Data sources:** `.venruk/store/`, passport timeline, PC-08 learning events — **no invented facts** (EKPP K1 rule).

**Privacy:** Local-first; surprises never leak cross-tenant; disable in `.venruk.yml`.

---

## DPO-11 — Install welcome experience

Inspired by liteLLM / Claude CLI first-run polish.

**First `venruk` invocation per machine shows:**

```
┌─ Venruk ────────────────────────────────────────┐
│  Engineering intelligence for your repository │
│  Version: 1.2.0  ·  Repo: acme/api            │
│                                               │
│  Suggested next steps:                        │
│    venruk scan .                              │
│    venruk onboard .                           │
│    venruk dashboard                           │
│                                               │
│  Docs: https://…  ·  venruk welcome --plain   │
└───────────────────────────────────────────────┘
```

**Implementation seam:** `cli/output/console.py` · Rich panel · optional Unicode/ASCII art asset in package data.

**GA note:** P-09 may ship **plain version line only**; full card is post-GA DPO-11.

---

## North-star (DPO)

Stranger with SaaS idea → `venruk product init` → market brief + Authority Stack + gap matrix + sprint plan + suggested repo structure **< 60 minutes** — before feature code.

---

## Relationship to GA work

| In scope pre-GA | Post-GA DPO |
|-----------------|-------------|
| P-05…P-10 customer paths | DPO-01…DPO-11 |
| PR Velocity, Platform Velocity | DPO acquisition wedge for greenfield |
| EKPP onboard, blueprint, passport | DPO extends with market + plan + structure |
| Diagram Generator G-25 | Feeds DPO-08 high-level topology |

**Do not** schedule DPO implementation sprints until P-10 exit sign-off.

---

END
