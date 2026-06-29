# Venruk Face — Frontend Agreement


| Field             | Value                                                                      |
| ----------------- | -------------------------------------------------------------------------- |
| **Status**        | **Signed — S0 authorized; S1 after gap audit complete**                    |
| **Version**       | frontend-agreement-v1.2.0                                                  |
| **Date**          | 2026-06-29                                                                 |
| **Parent plan**   | [MASTER_VENRUK_NEXTGEN_PLAN.md](./MASTER_VENRUK_NEXTGEN_PLAN.md) Part 1    |
| **Governing law** | [FACE_FREEZE_v3_ARB_REPORT.md](../04-product/FACE_FREEZE_v3_ARB_REPORT.md) |
| **Spec detail**   | [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md)                             |


> **v1.2.0 changes from v1.1.0:** Added Canonical vs Derived rule (§2.3), extended widget registry metadata (§7.1), explainability grammar contract (§8.4), prediction unavailable state (§7.1), architecture freeze declaration (§15). Added sign-off item 13.

> **v1.1.0 changes from v1.0.0:** Added WorkspaceCompositionStrategy protocol (§3.1, §13), API contract rules (§9.1), test naming convention (§11), className field and React.memo requirement (§7.2), full keyboard shortcut list (§10.3), contract tests (§11), corrected signature block (§12). Minor: compliance profile (§5.1), Recharts in stack (§4.1), script reference (§6.1), related docs (§14).

---

## 1. Purpose

This document is the **explicit agreement** between product and engineering on what the Venruk Face **web frontend** is, what it is not, and what must exist before Face sprint **S1** (first frontend implementation) may start.

Until every **Sign-off** checkbox in §12 is marked, **no Face frontend code** is authorized beyond what already exists in the repository.

---

## 2. Product definition

### 2.1 What we are building

The **Venruk Engineering Intelligence Workspace (Web Console)** — Phase 5D of the platform migration plan (5A=CLI, 5B=PR Markdown, 5C=MCP, 5D=Web Console).

It is **not** a generic metrics dashboard. It is the primary **visual operating environment** for:

- Developers and lead engineers (daily triage)
- Security engineers (reachability review)
- Platform / fleet operators
- Executives (risk posture without jargon)
- Future AI agents (via MCP — separate surface; web consumes same BFF DTOs)

### 2.2 Name vs behavior (critical)


| Term                                            | Meaning in this agreement                                                        |
| ----------------------------------------------- | -------------------------------------------------------------------------------- |
| **Adaptive Engineering Intelligence Workspace** | **Product name** for the whole Face + 2031 program                               |
| **Face frontend (this agreement)**              | **Static composition** — fixed widget lists per mode                             |
| **2031 frontend delta**                         | **Adaptive composition** — same widgets, dynamic selection/order (Part 3, later) |


**Agreed phasing:** Ship a **complete static workspace first**. Adaptive behavior is a **2031 upgrade**, not a Face MVP requirement.

### 2.3 Canonical vs Derived objects (law — never violate)

```
CANONICAL — persisted, source of truth:
  IntelligenceSnapshot · EngineeringWorkspace · EngineeringProjection
  ScanReport · Decision Records · Capability IDs

DERIVED — computed at read time, NEVER persisted:
  Health Score · Risk Score · Architecture Score
  Engineering Brief · AI Summary · Recommendations
  Dashboard Cards · Widgets · Trend Charts · Reports · Widgets
```

**The rule:** Derived objects are always computed from canonical intelligence. Never write a derived object to any database, cache-as-truth, or localStorage as authoritative state. They may be cached for performance, but the cache is always invalidatable and never treated as the source of truth.

This applies on the **frontend too**: no React state or localStorage entry may store a computed score, ranking, or recommendation as if it were ground truth. Profile/density preferences are fine to persist. Computed intelligence is not.

---

## 3. Scope boundaries

### 3.1 In scope (Face frontend — S1–S10)


| Area                     | Deliverable                                                                                                                      |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| **Shell**                | Sidebar · header · mode routing · profile/density controls · loading/error boundaries                                            |
| **Modes**                | 9 static workspace modes (see §5)                                                                                                |
| **Widgets**              | 65 React components consuming typed DTOs from BFF                                                                                |
| **VDS**                  | Venruk Design System — tokens, widget frame, evidence/severity patterns                                                          |
| **Engineering hero**     | 4-block IA (see §6)                                                                                                              |
| **Data layer**           | TanStack Query hooks · no direct Python imports · no business logic in widgets                                                   |
| **Composition protocol** | `WorkspaceCompositionStrategy` + `StaticModeComposition` created in S1 (enables 2031 upgrade without frontend surgery — see §13) |
| **Quality**              | WCAG 2.2 AA · Lighthouse budget · architecture import tests · green/red test naming                                              |
| **UX polish**            | Keyboard shortcuts · command palette (⌘K) · shareable URLs · responsive layout                                                   |


### 3.2 Out of scope (Face frontend — deferred)


| Item                                                   | Deferred to                                  |
| ------------------------------------------------------ | -------------------------------------------- |
| Adaptive widget reordering by intent                   | Part 3 — 2031 (Y33)                          |
| AI / Insights / Agent sidebar modes                    | Part 3 — 2031                                |
| ConversationPanel ("Ask Venruk" overlay)               | Part 3 — 2031                                |
| Tier-gated 2031 modes (Provenance, Threats, Memory, …) | Part 3 — 2031                                |
| Live SSE workspace patches (no full reload)            | Foundation FND4 + 2031 Y36                   |
| IDE webview (VS Code / JetBrains)                      | Separate track after Face RC                 |
| Mobile-native app                                      | Post-2031                                    |
| Wallboard / TV mode                                    | Post-Face RC (Executive ViewDTO subset only) |
| New BFF endpoints without written approval             | Any sprint                                   |
| Rewriting backend intelligence in React                | **Forbidden always**                         |


### 3.3 Parallel work (not Face frontend)

**Foundation (FND1–FND6)** is backend-only — SSE, SLOs, storage, enterprise. It may run in parallel but **must not change** widget contracts without a frontend impact review.

---

## 4. Technology agreement

### 4.1 Stack (fixed for Face)


| Layer        | Choice                                                          | Location                           |
| ------------ | --------------------------------------------------------------- | ---------------------------------- |
| Framework    | **Next.js 14** App Router                                       | `src/venruk/dashboard/web/`        |
| UI library   | **React 18** + TypeScript (strict)                              | same                               |
| Styling      | **CSS variables + VDS tokens** (extend existing dark theme)     | `globals.css` → `src/vds/tokens/`  |
| Server data  | **TanStack Query** (to be added in S1)                          | `src/lib/hooks/`                   |
| Charts       | **Recharts** (TrendChartWidget, VulnerabilityTrendWidget, etc.) | approved, already in ecosystem     |
| Build output | Static export → FastAPI serves                                  | `next.config.mjs` → `../frontend/` |
| BFF          | Existing FastAPI routes only                                    | `src/venruk/dashboard/server.py`   |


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

Layer import law (from VENRUK_FACE_ARCHITECTURE2.md):
  surface → projection only (for experience surfaces)
  surface → contract only  (for export surfaces)
  Never: surface → intelligence, surface → scanners
```

---

## 5. Modes agreement

### 5.1 Nine Face modes (static)


| Mode ID       | Label       | Default profile | Default density | Primary persona                        |
| ------------- | ----------- | --------------- | --------------- | -------------------------------------- |
| `engineering` | Engineering | developer       | standard        | Developer / lead — **default landing** |
| `executive`   | Executive   | executive       | summary         | CTO / VP                               |
| `security`    | Security    | developer       | standard        | AppSec                                 |
| `platform`    | Platform    | lead            | standard        | Platform / SRE                         |
| `fleet`       | Fleet       | lead            | standard        | Org admin                              |
| `repository`  | Repository  | developer       | standard        | Repo owner                             |
| `compliance`  | Compliance  | compliance      | standard        | Audit / GRC                            |
| `trends`      | Trends      | lead            | standard        | Engineering manager                    |
| `benchmarks`  | Benchmarks  | developer       | standard        | Platform / Venruk team                 |


### 5.2 Mode behavior

- Registered in `**WorkspaceModeRegistry`** — not hardcoded only in router.
- **URL-addressable:** `?mode=engineering&profile=developer&density=standard`
- **Persisted:** localStorage per mode per user (profile + density).
- **Fleet fallback:** single-repo install → helpful message, not empty tables.
- **Default landing:** Engineering mode only. No other mode may be the landing page.

### 5.3 Retiring current shell patterns

The existing `page.tsx` patterns below are **replaced**, not extended:

- `activeTab === "overview"` with executive grade in header → **removed**
- `VulnerabilitiesTable` + `FleetHealth` as ad-hoc overview → absorbed into mode widgets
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
│  (NOT one composite "health grade" as hero)                 │
└─────────────────────────────────────────────────────────────┘
```

**Repository Health as a single composite score is explicitly rejected as the hero element.** It may appear as one item inside the Indicator Strip. It is never the first thing the user sees.

Reference implementation for data shape: `scripts/venruk_dashboard.py` (terminal dogfood — read before building React version).

### 6.2 Profile redaction (ReportProfile)


| Field / behavior                | developer | lead | executive |
| ------------------------------- | --------- | ---- | --------- |
| Fix commands (`$ venruk fix …`) | ✅         | ❌    | ❌         |
| Full decision rationale         | ✅         | ✅    | ❌         |
| CVE IDs / rule codes            | ✅         | ✅    | ❌         |
| Business impact language        | optional  | ✅    | required  |
| Decisions shown                 | 5         | 5    | 3         |


Redaction is applied at **ScanReport generation and ViewDTO projection** — not at display time in React. Widgets receive already-redacted data. They must not infer or reconstruct redacted fields.

### 6.3 Density (information depth)


| Density    | Max widgets visible | Use case           |
| ---------- | ------------------- | ------------------ |
| `summary`  | 4                   | Executive glance   |
| `standard` | 8                   | Daily work         |
| `forensic` | 16                  | Deep investigation |


Density limits apply in **static** composition (Face). Adaptive limits reuse the same numbers in 2031.

---

## 7. Widget agreement

### 7.1 Catalog

- **65 widgets** — authoritative list in [WIDGETS.md](./WIDGETS.md).
- Each widget: one DTO type · one engineering question · loading/error/empty states · drill-down to evidence.
- Every widget wrapped in `**React.memo`** — no exceptions. Profile or density changes must not cause all 65 widgets to re-render.
- Evidence always shown **before** AI opinion in any widget that shows AI-generated content.

**Widget state rules — all states required:**


| State                  | Requirement                                                                                                                                                  |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Loading                | Skeleton visible within 100ms — never a spinner on first load                                                                                                |
| Error                  | Useful message identifying which panel failed · Retry button                                                                                                 |
| Empty                  | Explains why empty (e.g. "No scan data yet — run venruk scan") — never blank space                                                                           |
| Prediction unavailable | "Insufficient data for prediction — N data points required" · Never show a confidence indicator · Never fabricate a value · Never fall back silently to zero |


**Extended widget registration metadata** (for WorkspaceModeRegistry and plugin readiness):

```typescript
interface WidgetRegistration {
  widget_id:       string;          // unique slug e.g. "engineering-brief"
  version:         string;          // semver e.g. "1.0.0"
  owner:           string;          // team or individual responsible
  category:        WidgetCategory;  // Architecture | Security | Quality | Delivery | AI | ...
  supported_modes: ModeId[];        // which modes this widget may appear in
  permissions:     Scope[];         // auth scopes required to view e.g. ["repo:read"]
  required_dtos:   string[];        // DTO type names this widget needs
  dependencies:    string[];        // other widget_ids (rare — only for composed widgets)
  feature_flag?:   string;          // optional — gates widget behind a feature flag for 2031 rollout
}
```

This metadata is registered at startup, not at render time. It enables:

- The WorkspaceModeRegistry to know which widgets are valid for each mode
- The TierFeatureGate (2031) to show/hide widgets per tier without modifying widget code
- Future marketplace plugins to declare their widgets without modifying core code

### 7.2 Widget contract (TypeScript)

```typescript
interface WorkspaceWidgetProps<T> {
  dto: T;                                    // typed — never `any`
  profile: ReportProfile;
  density: Density;
  loading?: boolean;
  error?: Error | null;
  onDrillDown?: (evidenceId: string) => void; // every metric must be drillable
  className?: string;                        // for layout composition
}

// Widget rules:
// ✅ React.memo wrapping on every widget
// ✅ loading skeleton visible within 100ms
// ✅ error state with useful message (not generic "something went wrong")
// ✅ empty state that explains why (not blank space)
// ❌ No severity computation (comes from DTO — never computed in React)
// ❌ No business logic of any kind
// ❌ No fetch() inside widget body (use TanStack Query hooks at page/mode level)
```

### 7.3 Delivery batches (order agreed)


| Batch | Sprints | Modes / domains                                    | ~Count |
| ----- | ------- | -------------------------------------------------- | ------ |
| **A** | S5–S6   | Engineering hero + Security core                   | 18     |
| **B** | S7      | Executive · Repository · Platform · Fleet          | 18     |
| **C** | S7      | Quality · Delivery · Compliance · Workflow widgets | 15     |
| **D** | S8      | AI · Explainability · Portfolio · Benchmark        | 14     |


Total: 65 widgets across 4 batches.

**Priority rule:** Batch A must pass **developer persona review** before Batch B starts.

### 7.4 Existing widgets


| Current component      | Disposition                                                   |
| ---------------------- | ------------------------------------------------------------- |
| `SummaryWidget`        | Migrate to VDS frame or replace with `EngineeringBriefWidget` |
| `KpiWidget`            | Retain — align to `KPIDTO`                                    |
| `TrendWidget`          | Retain — align to `TrendSeriesDTO`                            |
| `FleetHealth`          | Retain — align to `FleetHealthDTO`                            |
| `VulnerabilitiesTable` | Replace with mode-specific security widgets                   |
| `CTOScoreCard`         | **Remove as hero** — may become one Indicator Strip item only |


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
- **Severity:** colour + symbol + text — **never colour alone** (WCAG 2.2 AA requirement).
- **Motion:** subtle — `--transition-fast` / `--transition-normal` only; no decorative animation on data.
- **Density:** comfortable spacing for forensic mode; tighter for summary.

### 8.3 VDS ownership


| Role                    | Responsibility                                     |
| ----------------------- | -------------------------------------------------- |
| **Product / UX**        | Approve hero IA · persona review gates · copy tone |
| **Frontend lead**       | Token definitions · WidgetFrame · component API    |
| **Principal Architect** | Evidence-before-AI grammar · import law            |
| **Accessibility**       | WCAG 2.2 AA sign-off before Face RC                |


**Not adopting:** third-party UI kit as primary (shadcn/MUI clone-as-product). VDS is Venruk-specific.

### 8.4 Explainability grammar (AI-generated fields)

Any field in any widget that was produced by an AI model — whether a brief sentence, a recommendation ranking, or a risk assessment — must carry the following explainability data when available:

```typescript
interface ExplainabilityData {
  evidence:      string[];                        // snapshot field paths supporting this claim
  confidence:    "high" | "medium" | "low";       // model's confidence level
  reasoning:     string;                          // plain English: how this was derived
  timestamp:     string;                          // ISO 8601: when this was generated
  source:        string;                          // "deterministic-v1" | "claude-sonnet-4-6" | ...
  alternatives?: string[];                        // other conclusions that were considered
}
```

**Grammar rules:**

- Every AI-generated field in the UI shows at minimum `EvidenceBadge` (citing evidence refs) and `ConfidenceBadge` (high/medium/low).
- The `reasoning` field is shown on hover or expand — not inline by default.
- If `source` is `"deterministic-v1"` (rule-based, no AI), no AI badge is shown.
- If explainability data is absent on an AI-generated field, the widget must show "No explanation available" rather than hiding the issue.
- No AI output is ever displayed without at least confidence level. No exceptions.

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

**No new BFF endpoints without written approval.** If a widget needs a field not in the current ViewDTO, stop and report to Manu. Do not create a new endpoint or add Python backend code.

### 9.2 API contract rules (apply to all BFF endpoints)

These rules apply to every existing endpoint and any future approved endpoint:

```
Pagination:   Cursor-based on all list endpoints. Max 100 items per page.
              Never offset-based pagination. Never return 10,000 findings in one response.
              Large finding lists (>1000): stream as NDJSON if Accept: application/x-ndjson

Content-Type: application/json; charset=utf-8  (all responses)

Scan reports: X-Content-Hash: sha256:{hash}  (integrity verification header on all report responses)

Versioning:   URL path versioning only (/v1/, /v2/)
              No query-parameter versioning ever

Auth:         Bearer token with tenant_id claim
              Every endpoint validates that token's tenant_id matches the resource's tenant_id
              Cross-tenant access → 403, logged to audit trail

Rate limits:  Per-tenant, per-endpoint (never per-IP — multi-tenant requirement)
              Response headers: X-RateLimit-Remaining, X-RateLimit-Reset

Errors:       RFC 9457 Problem Details format:
              { type, title, status, detail, instance }
              type: "https://venruk.com/errors/{error-code}"
              Never expose stack traces or internal Python field names
```

### 9.3 Data freshness (Foundation adds headers; Face must render)

When Foundation ships stale policy, every view response may include:

```json
"data_freshness": { "computed_at": "...", "age_seconds": 1847, "status": "fresh|warn|stale" }
```

Face frontend **must** display freshness badge when present (S7 or S10):

- `fresh` → "As of N minutes ago" (green, subtle)
- `warn` → "⚠ Stale — as of N hours ago" (yellow badge)
- `stale` → "⛔ Very stale — as of N days ago — [Scan now]" (red badge)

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
  Platform
  Fleet
  Repository
  Compliance
  Trends
  Benchmarks
──────────────────
[Profile ▾]  [Density ▾]  [Settings]
```

### 10.2 Responsive


| Breakpoint | Behavior          |
| ---------- | ----------------- |
| ≥ 1280px   | Full sidebar      |
| < 1280px   | Icon-only sidebar |
| < 768px    | Drawer navigation |


### 10.3 Keyboard shortcuts (Face S10)

Complete agreed shortcut list:


| Key             | Action                                         |
| --------------- | ---------------------------------------------- |
| `g` then `e`    | Engineering mode                               |
| `g` then `x`    | Executive mode                                 |
| `g` then `s`    | Security mode                                  |
| `g` then `p`    | Platform mode                                  |
| `g` then `f`    | Fleet mode                                     |
| `g` then `r`    | Repository mode                                |
| `g` then `c`    | Compliance mode                                |
| `g` then `t`    | Trends mode                                    |
| `g` then `b`    | Benchmarks mode                                |
| `s`             | Trigger scan (confirmation dialog required)    |
| `d`             | Cycle density: summary → standard → forensic   |
| `p`             | Cycle profile: developer → lead → executive    |
| `/`             | Focus search (when search ships in Foundation) |
| `?`             | Open shortcut help sheet                       |
| `⌘K` / `Ctrl+K` | Command palette                                |
| `Escape`        | Close any open panel or modal                  |


---

## 11. Quality gates (Face frontend)


| Gate                                   | Target                                                        | Sprint      | Test naming                               |
| -------------------------------------- | ------------------------------------------------------------- | ----------- | ----------------------------------------- |
| Architecture import tests (Python)     | Widgets never import from src/venruk/ Python paths            | S2          | `test_layer_imports_green.py` / `_red.py` |
| Architecture import tests (TypeScript) | Widget files have no forbidden imports                        | S2          | `widget-imports.test.ts`                  |
| TypeScript strict                      | Zero `any` anywhere                                           | S1+         | TS compiler                               |
| ScanReport determinism                 | Same (snapshot_id, profile) → byte-identical ScanReport       | S2          | `test_scan_report_determinism_green.py`   |
| DiffEngine determinism                 | Same inputs → identical DiffResult always                     | S2          | `test_diff_engine_determinism_green.py`   |
| Profile redaction contract             | Executive profile cannot contain developer-only fields        | S2          | `test_profile_redaction_green.py`         |
| WorkspaceCompositionStrategy           | Protocol + StaticModeComposition exist and are tested         | S1          | `test_composition_strategy_green.py`      |
| WCAG 2.2 AA                            | axe-core CI green                                             | S10         | axe-core CI                               |
| Lighthouse performance                 | Mode bundle ≤ 150 kB gzipped; mode switch < 300ms             | S10         | Lighthouse CI                             |
| Loading skeleton                       | Visible within 100 ms per widget                              | S5+         | Manual + Lighthouse                       |
| Persona review                         | 5 personas pass (developer, manager, security, CTO, platform) | S5, S6, S10 | Product review checklist                  |
| Widget coverage                        | 65/65 registered · ≥90% live data                             | S8          | Widget registry check                     |
| React.memo                             | Every widget wrapped — verified by linting rule               | S5+         | ESLint rule                               |


**Test naming convention (entire codebase):**

- Python: `test_{subject}_green.py` (passing) and `test_{subject}_red.py` (TDD failing)
- TypeScript: `{subject}.test.ts` for passing, `{subject}.failing.test.ts` for expected failures
- Never use plain `test_{subject}.py` — always suffix with `_green` or `_red`

---

## 12. Sign-off (required before S1)

All boxes must be checked before any S1 code is authorized.


| #   | Decision                                                                       | Owner               | Approved  |
| --- | ------------------------------------------------------------------------------ | ------------------- | --------- |
| 1   | Static-first Face, adaptive composition deferred to 2031 Sprint                | Manu (Product)      | ✅ approved |
| 2   | Engineering mode is the one and only default landing                           | Manu (Product)      | ✅ approved |
| 3   | 4-block Engineering hero (no composite grade hero — ever)                      | Manu (Product)      | ✅ approved |
| 4   | Widget batch delivery order A → B → C → D                                      | Manu (Product)      | ✅ approved |
| 5   | Next.js 14 enhance-in-place (not rewrite, not separate repo)                   | Frontend lead       | ✅ approved |
| 6   | TanStack Query + VDS folder structure as specified in §8.1                     | Frontend lead       | ✅ approved |
| 7   | `WorkspaceCompositionStrategy` + `StaticModeComposition` created in S1         | Frontend lead       | ✅ approved |
| 8   | Surface import law enforced · no logic in widgets · React.memo on all widgets  | Principal Architect | ✅ approved |
| 9   | BFF-only data · no new endpoints without approval · API contract rules in §9.2 | Principal Architect | ✅ approved |
| 10  | Test naming convention `_green` / `_red` throughout                            | Principal Architect | ✅ approved |
| 11  | Dark-first VDS extending current palette · severity = colour + symbol + text   | UX / Product        | ✅ approved |
| 12  | Static view URLs for SSRF compliance · no secrets in frontend bundle           | Security            | ✅ approved |
| 13  | Architecture is frozen — no changes without formal amendment and impact review | All                 | ✅ approved |


**Implementation start date:** ____29.06.2026___________ (after all 13 boxes are checked)

**Signed:**


| Role                 | Name   | Date       |
| -------------------- | ------ | ---------- |
| Product owner (Manu) | Mohana | 29.06.2026 |
| Frontend lead        | Mohana | 29.06.2026 |
| Principal Architect  | Mohana | 29.06.2026 |
| UX / Product         | Mohana | 29.06.2026 |
| Security             | mohana | 29.06.2026 |


---

## 13. What happens after sign-off

1. **S0** — Gap audit: `package.json`, existing routes, existing components, BFF endpoints, snapshot fields vs this agreement. Report any mismatches before touching code.
2. **S1** — Shell + mode registry + VDS skeleton + TanStack Query + `**WorkspaceCompositionStrategy` protocol + `StaticModeComposition` implementation** (no feature widgets yet).
  - `WorkspaceCompositionStrategy` in `src/venruk/platform/composition.py`
  - `StaticModeComposition` with correct widget lists per mode (from WIDGETS.md)
  - Both implementations produce `list[WidgetDTO]` — same output contract, different selection logic
  - This is what allows the 2031 Sprint to upgrade to `AdaptiveCompositionEngine` without touching any widget component
3. **S2** — Architecture CI before widget flood: import tests green, determinism tests green, redaction tests green.
4. **S5+** — Widget batches per §7.3.

**Amendment rule:** Any change to §5 modes, §6 hero IA, §4 stack, or §9 BFF endpoints requires a **Frontend Agreement amendment** with version bump and re-sign-off on affected items.

---

## 14. Related documents


| Document                                                                   | Relationship                                      |
| -------------------------------------------------------------------------- | ------------------------------------------------- |
| [MASTER_VENRUK_NEXTGEN_PLAN.md](./MASTER_VENRUK_NEXTGEN_PLAN.md)           | Program sprints S0–S10                            |
| [FINAL_VENRUK_FACE.md](./FINAL_VENRUK_FACE.md)                             | Detailed Face spec                                |
| [FINAL_VENRUK_FOUNDATION.md](./FINAL_VENRUK_FOUNDATION.md)                 | Foundation Sprint spec                            |
| [FINAL_VENRUK_2031.md](./FINAL_VENRUK_2031.md)                             | 2031 Sprint spec (adaptive composition)           |
| [WIDGETS.md](./WIDGETS.md)                                                 | 65-widget catalog with DTOs and mode compositions |
| [VENRUK_FACE_ARCHITECTURE2.md](./VENRUK_FACE_ARCHITECTURE2.md)             | Definitive layer architecture law                 |
| [FACE_FREEZE_v3_ARB_REPORT.md](../04-product/FACE_FREEZE_v3_ARB_REPORT.md) | Architecture freeze governing law                 |


---

## 15. Architecture freeze declaration

**The architecture is frozen as of this agreement.**

The Venruk platform architecture has been through multiple review cycles (PQP, ARB, Architecture Freeze v3), external reviews (Claude + Cursor), and a full gap analysis. It has reached the point where further architectural evolution produces diminishing returns. The value now comes from implementation.

**What "frozen" means:**

- No layer may be added, renamed, or removed without a formal architecture amendment document.
- No responsibility may move between layers without an impact review on all dependents.
- No new external contract may be introduced (ScanReport v1 remains the only one).
- The dependency direction (compute → persistence → intelligence → projection → surface) is permanent.

**What "frozen" does not mean:**

- New widgets may be added to the Widget Registry without an amendment.
- New ViewDTO types may be added to serve new widget data without an amendment.
- Bug fixes, performance improvements, and correctness changes to existing layers do not require amendments.
- The 2031 Sprint adds the Experience Layer, which was already reserved in the architecture. This is an extension, not a redesign.

**When to revisit:**
Only after the Face Sprint is implemented, used in production, and a genuine architectural violation is found through real-world usage — not through further thought experiments.

---

*Signed 2026-06-29 (Mohana). S0 gap audit authorized. S1 implementation after S0 report.*