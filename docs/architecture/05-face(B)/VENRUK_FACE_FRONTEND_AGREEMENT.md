# Venruk Face — Frontend Agreement

| Field | Value |
|-------|-------|
| **Status** | **Draft for sign-off — no implementation until approved** |
| **Version** | frontend-agreement-v1.0.0 |
| **Date** | 2026-06-29 |
| **Parent plan** | [MASTER_VENRUK_NEXTGEN_PLAN.md](./MASTER_VENRUK_NEXTGEN_PLAN.md) Part 1 |
| **Governing law** | [FACE_FREEZE_v3_ARB_REPORT.md](../04-product/FACE_FREEZE_v3_ARB_REPORT.md) |
| **Spec detail** | [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md) |

---

## 1. Purpose

This document is the **explicit agreement** between product and engineering on what the Venruk Face **web frontend** is, what it is not, and what must exist before Face sprint **S1** (first frontend implementation) may start.

Until every **Sign-off** checkbox in §12 is marked, **no Face frontend code** is authorized beyond what already exists in the repository.

---

## 2. Product definition

### 2.1 What we are building

The **Venruk Engineering Intelligence Workspace (Web Console)** — Phase 5D of the platform.

It is **not** a generic metrics dashboard. It is the primary **visual operating environment** for:

- Developers and lead engineers (daily triage)
- Security engineers (reachability review)
- Platform / fleet operators
- Executives (risk posture without jargon)
- Future AI agents (via MCP — separate surface; web consumes same BFF DTOs)

### 2.2 Name vs behavior (critical)

| Term | Meaning in this agreement |
|------|---------------------------|
| **Adaptive Engineering Intelligence Workspace** | **Product name** for the whole Face + 2031 program |
| **Face frontend (this agreement)** | **Static composition** — fixed widget lists per mode |
| **2031 frontend delta** | **Adaptive composition** — same widgets, dynamic selection/order (Part 3, later) |

**Agreed phasing:** Ship a **complete static workspace first**. Adaptive behavior is a **2031 upgrade**, not a Face MVP requirement.

---

## 3. Scope boundaries

### 3.1 In scope (Face frontend — S1–S10)

| Area | Deliverable |
|------|-------------|
| **Shell** | Sidebar · header · mode routing · profile/density controls · loading/error boundaries |
| **Modes** | 9 static workspace modes (see §5) |
| **Widgets** | 65 React components consuming typed DTOs from BFF |
| **VDS** | Venruk Design System — tokens, widget frame, evidence/severity patterns |
| **Engineering hero** | 4-block IA (see §6) |
| **Data layer** | TanStack Query hooks · no direct Python imports · no business logic in widgets |
| **Quality** | WCAG 2.2 AA · Lighthouse budget · architecture import tests |
| **UX polish** | Keyboard shortcuts · command palette (⌘K) · shareable URLs · responsive layout |

### 3.2 Out of scope (Face frontend — deferred)

| Item | Deferred to |
|------|-------------|
| Adaptive widget reordering by intent | Part 3 — 2031 (Y33) |
| AI / Insights / Agent sidebar modes | Part 3 — 2031 |
| ConversationPanel (“Ask Venruk” overlay) | Part 3 — 2031 |
| Tier-gated 2031 modes (Provenance, Threats, Memory, …) | Part 3 — 2031 |
| Live SSE workspace patches (no full reload) | Foundation FND4 + 2031 Y36 |
| IDE webview (VS Code / JetBrains) | Separate track after Face RC |
| Mobile-native app | Post-2031 |
| Wallboard / TV mode | Post-Face RC (Executive ViewDTO subset only) |
| New BFF endpoints without written approval | Any sprint |
| Rewriting backend intelligence in React | **Forbidden always** |

### 3.3 Parallel work (not Face frontend)

**Foundation (FND1–FND6)** is backend-only — SSE, SLOs, storage, enterprise. It may run in parallel but **must not change** widget contracts without a frontend impact review.

---

## 4. Technology agreement

### 4.1 Stack (fixed for Face)

| Layer | Choice | Location |
|-------|--------|----------|
| Framework | **Next.js 14** App Router | `src/venruk/dashboard/web/` |
| UI library | **React 18** + TypeScript (strict) | same |
| Styling | **CSS variables + VDS tokens** (extend existing dark theme) | `globals.css` → `src/vds/tokens/` |
| Server data | **TanStack Query** (to be added in S1) | `src/lib/hooks/` |
| Build output | Static export → FastAPI serves | `next.config.mjs` → `../frontend/` |
| BFF | Existing FastAPI routes only | `src/venruk/dashboard/server.py` |

**Agreement:** Enhance the existing Next.js app. **Do not** replace with Vite-only SPA, separate React repo, or alternate framework without a new agreement.

### 4.2 Dependencies policy

- **No new npm packages** in S1+ without written justification (name, size, why not inline).
- **Approved additions (planned):** `@tanstack/react-query` (S1).
- **Deferred evaluation:** command palette library, virtualization (`@tanstack/react-virtual`), axe-core CI — decide in S2/S10.

### 4.3 Architecture rules (CI-enforced)

```
React components = SURFACE layer

✅ Allowed:  fetch via TanStack Query hooks → BFF → ViewDTO / WidgetDTO
❌ Forbidden: import from src/venruk/ Python modules
❌ Forbidden: compute severity, scores, rankings, or recommendations in React
❌ Forbidden: fetch() directly inside widget components
❌ Forbidden: edit src/venruk/dashboard/frontend/ (build output)
❌ Forbidden: use `any` in TypeScript
```

---

## 5. Modes agreement

### 5.1 Nine Face modes (static)

| Mode ID | Label | Default profile | Default density | Primary persona |
|---------|-------|-----------------|-----------------|-----------------|
| `engineering` | Engineering | developer | standard | Developer / lead — **default landing** |
| `executive` | Executive | executive | summary | CTO / VP |
| `security` | Security | developer | standard | AppSec |
| `platform` | Platform | lead | standard | Platform / SRE |
| `fleet` | Fleet | lead | standard | Org admin |
| `repository` | Repository | developer | standard | Repo owner |
| `compliance` | Compliance | compliance | standard | Audit / GRC |
| `trends` | Trends | lead | standard | Engineering manager |
| `benchmarks` | Benchmarks | developer | standard | Platform / Venruk team |

### 5.2 Mode behavior

- Registered in **`WorkspaceModeRegistry`** — not hardcoded only in router.
- **URL-addressable:** `?mode=engineering&profile=developer&density=standard`
- **Persisted:** localStorage per mode per user (profile + density).
- **Fleet fallback:** single-repo install → helpful message, not empty tables.
- **Default landing:** Engineering mode (not “overview” / grade hero).

### 5.3 Retiring current shell patterns

The existing `page.tsx` patterns below are **replaced**, not extended:

- `activeTab === "overview"` with executive grade in header → **removed**
- `VulnerabilitiesTable` + `FleetHealth` as ad-hoc overview → ** absorbed into mode widgets**
- Hero **composite grade** as primary element → **rejected** (see §6)

---

## 6. Information architecture agreement

### 6.1 Engineering Mode hero (frozen — do not redesign)

Approved layout for Engineering mode landing:

```
┌─────────────────────────────────────────────────────────────┐
│  ENGINEERING BRIEF                                          │
│  Stand-up narrative · evidence links · deterministic default│
├──────────────────────────────┬──────────────────────────────┤
│  DECISION QUEUE (top 5)      │  RISK DELTA                  │
│  action · rationale · effort │  introduced / fixed / since  │
├──────────────────────────────┴──────────────────────────────┤
│  INDICATOR STRIP — exactly 4 named indicators               │
│  (NOT one composite “health grade” as hero)                   │
└─────────────────────────────────────────────────────────────┘
```

Reference implementation for data shape: `scripts/venruk_dashboard.py --face`.

### 6.2 Profile redaction (ReportProfile)

| Field / behavior | developer | lead | executive |
|------------------|:-----------:|:----:|:---------:|
| Fix commands (`$ venruk fix …`) | ✅ | ❌ | ❌ |
| Full decision rationale | ✅ | ✅ | ❌ |
| CVE IDs / rule codes | ✅ | ✅ | ❌ |
| Business impact language | optional | ✅ | required |
| Decisions shown | 5 | 5 | 3 |

### 6.3 Density (information depth)

| Density | Max widgets visible | Use case |
|---------|---------------------|----------|
| `summary` | 4 | Executive glance |
| `standard` | 8 | Daily work |
| `forensic` | 16 | Deep investigation |

Density limits apply in **static** composition (Face). Adaptive limits reuse the same numbers in 2031.

---

## 7. Widget agreement

### 7.1 Catalog

- **65 widgets** — authoritative list in [WIDGETS.md](./WIDGETS.md).
- Each widget: one DTO type · one engineering question · loading/error/empty states · drill-down to evidence.

### 7.2 Widget contract (TypeScript)

```typescript
interface WorkspaceWidgetProps<T> {
  dto: T;
  profile: ReportProfile;
  density: Density;
  loading?: boolean;
  error?: Error | null;
  onDrillDown?: (evidenceId: string) => void;
}
```

### 7.3 Delivery batches (order agreed)

| Batch | Sprints | Modes / domains | ~Count |
|-------|---------|-----------------|--------|
| **A** | S5–S6 | Engineering hero + Security core | 18 |
| **B** | S7 | Executive · Repository · Platform · Fleet | 18 |
| **C** | S7 | Quality · Delivery · Compliance · Workflow widgets | 15 |
| **D** | S8 | AI · Explainability · Portfolio · Benchmark | 14 |

**Priority rule:** Batch A must pass **developer persona review** before Batch B starts.

### 7.4 Existing widgets

| Current component | Disposition |
|-------------------|-------------|
| `SummaryWidget` | Migrate to VDS frame or replace with `EngineeringBriefWidget` |
| `KpiWidget` | Retain — align to `KPIDTO` |
| `TrendWidget` | Retain — align to `TrendSeriesDTO` |
| `FleetHealth` | Retain — align to `FleetHealthDTO` |
| `VulnerabilitiesTable` | Replace with mode-specific security widgets |
| `CTOScoreCard` | **Remove as hero** — may become one Indicator Strip item only |

---

## 8. Venruk Design System (VDS)

### 8.1 Location

```
src/venruk/dashboard/web/src/vds/
├── tokens/       colors · typography · motion · spacing
├── grammar/      evidence · confidence · severity · recommendation patterns
├── primitives/   WidgetFrame · Skeleton · EmptyState · ErrorState
└── components/   EvidenceBadge · SeverityBadge · ActionFooter (2031 adds TrustBadge)
```

### 8.2 Visual direction (agreed baseline)

- **Theme:** Dark-first — extend existing Supabase-inspired palette in `globals.css`.
- **Primary accent:** `#24b47e` (existing) — success / primary actions.
- **Severity:** colour + symbol + text — **never colour alone** (WCAG).
- **Motion:** subtle — `--transition-fast` / `--transition-normal` only; no decorative animation on data.
- **Density:** comfortable spacing for forensic mode; tighter for summary.

### 8.3 VDS ownership

| Role | Responsibility |
|------|----------------|
| **Product / UX** | Approve hero IA · persona review gates · copy tone |
| **Frontend lead** | Token definitions · WidgetFrame · component API |
| **Principal Architect** | Evidence-before-AI grammar · import law |
| **Accessibility** | WCAG 2.2 AA sign-off before Face RC |

**Not adopting:** third-party UI kit as primary (shadcn/MUI clone-as-product). VDS is Venruk-specific.

---

## 9. Data & API agreement

### 9.1 BFF endpoints (Face — use only these unless approved)

```
GET  /api/workspace/dashboards          → tab list + metadata
GET  /api/workspace/view/{kind}         → ViewDTO + widgets
GET  /api/workspace/report              → ScanReport v1 JSON
GET  /api/workspace/trends              → trend series
GET  /api/workspace/persona/{persona}   → pr · repo · fleet · audit routing
```

View kinds must use **static routes** (see `view-routes.ts` pattern) for SSRF scanner compliance.

### 9.2 Data freshness (Foundation adds headers; Face must render)

When Foundation ships stale policy, every view response may include:

```json
"data_freshness": { "computed_at": "...", "age_seconds": 1847, "status": "fresh|warn|stale" }
```

Face frontend **must** display freshness badge when present (S7 or S10).

---

## 10. Navigation & layout agreement

### 10.1 Shell layout

```
[Venruk wordmark]
──────────────────
[Repo · Last scan · Scan now]
──────────────────
  Engineering      ← default
  Executive
  Security
  … (9 modes)
──────────────────
[Profile ▾]  [Density ▾]  [Settings]
```

### 10.2 Responsive

| Breakpoint | Behavior |
|------------|----------|
| ≥ 1280px | Full sidebar |
| < 1280px | Icon-only sidebar |
| < 768px | Drawer navigation |

### 10.3 Keyboard (Face S10)

| Key | Action |
|-----|--------|
| `g` then `e` | Engineering mode |
| `g` then `x` | Executive |
| `g` then `s` | Security |
| `?` | Shortcut help |
| `⌘K` / `Ctrl+K` | Command palette |
| `/` | Focus search (when search ships in Foundation) |

---

## 11. Quality gates (Face frontend)

| Gate | Target | Sprint |
|------|--------|--------|
| Architecture import tests | Widgets never import Python paths | S2 |
| TypeScript strict | Zero `any` | S1+ |
| WCAG 2.2 AA | axe-core CI green | S10 |
| Lighthouse performance | Mode bundle ≤ 150 kB gzipped | S10 |
| Loading skeleton | Visible within 100 ms per widget | S5+ |
| Persona review | 5 personas pass (see mega plan) | S5, S6, S10 |
| Widget coverage | 65/65 registered · ≥90% live data | S8 |

---

## 12. Sign-off (required before S1)

| # | Stakeholder | Decision | Approved |
|---|-------------|----------|:--------:|
| 1 | **Manu / Product owner** | Static-first Face, adaptive in 2031 | ☐ |
| 2 | **Manu / Product owner** | 9 modes + Engineering default landing | ☐ |
| 3 | **Manu / Product owner** | 4-block Engineering hero (no grade hero) | ☐ |
| 4 | **Manu / Product owner** | Widget batch order A → B → C → D | ☐ |
| 5 | **Frontend lead** | Next.js 14 enhance-in-place (not rewrite) | ☐ |
| 6 | **Frontend lead** | TanStack Query + VDS folder structure | ☐ |
| 7 | **Principal Architect** | Surface import law + no logic in widgets | ☐ |
| 8 | **Principal Architect** | BFF-only data; no new endpoints without approval | ☐ |
| 9 | **UX / Product** | Dark-first VDS extending current palette | ☐ |
| 10 | **Security** | Static view URLs; no secrets in frontend | ☐ |

**Implementation start date:** _______________ (after all boxes checked)

**Signed:**

| Role | Name | Date |
|------|------|------|
| Product owner | | |
| Frontend lead | | |
| Principal Architect | | |

---

## 13. What happens after sign-off

1. **S0** — Gap audit: `package.json`, routes, components, BFF, snapshot fields vs this agreement.
2. **S1** — Shell + mode registry + VDS skeleton + TanStack Query (no feature widgets yet).
3. **S2** — Architecture CI before widget flood.
4. **S5+** — Widget batches per §7.3.

Any change to §5 modes, §6 hero IA, or §4 stack requires **Frontend Agreement amendment** (version bump).

---

## 14. Related documents

| Document | Relationship |
|----------|--------------|
| [MASTER_VENRUK_NEXTGEN_PLAN.md](./MASTER_VENRUK_NEXTGEN_PLAN.md) | Program sprints S0–S10 |
| [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md) | Detailed Face spec |
| [WIDGETS.md](./WIDGETS.md) | 65-widget catalog |
| [venruk_full_architecture_face_to_2031.png](./venruk_full_architecture_face_to_2031.png) | Static vs adaptive fork |

---

*Planning document only. No code authorized until §12 sign-off.*
