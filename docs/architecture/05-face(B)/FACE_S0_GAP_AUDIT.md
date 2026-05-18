# Face S0 — Gap Audit Report


| Field            | Value                                                                                  |
| ---------------- | -------------------------------------------------------------------------------------- |
| **Sprint**       | S0 (read-only audit — no code changes in this report)                                  |
| **Date**         | 2026-06-29                                                                             |
| **Authority**    | [VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md](./VENRUK_FACE_FRONTEND_AGREEMENT_v1.2.md) §13 |
| **Scope**        | `dashboard/web/` · BFF · snapshot · backend composition seam                           |
| **Out of scope** | Wave B · PQP · Gen 5 · 2031 adaptive · Foundation SSE                                  |


---

## Executive summary

**Verdict: S1 may proceed — with a defined gap list.**

The P0 Face foundation (snapshot → workspace → intelligence → ScanReport → ViewDTO) is **implemented and healthy**. The web console is a **thin prototype shell** that predates the signed frontend agreement. It violates several binding UX/architecture rules (overview landing, grade hero, ad-hoc tabs, fetch-in-components).

**Biggest gaps for S1:**

1. No `WorkspaceCompositionStrategy` / `StaticModeComposition` (`platform/composition.py` missing).
2. Mode registry ≠ agreement (10 legacy tabs including AI/Insights/Overview; not 9 static Face modes).
3. No VDS folder, TanStack Query, mode URL routing, profile/density controls.
4. Engineering 4-block hero data exists in ScanReport/intelligence but **not** in ViewDTO/widget shape the React shell consumes.
5. **0 / 65** catalog widgets implemented; 4 generic renderers only.

**Explicitly not starting:** Wave B, PQP execution, Gen 5 memory hooks (`repository_memory.reserved: "gen5"` in ScanReport is a placeholder only).

---

## 1. Frontend — `src/venruk/dashboard/web/`

### 1.1 Stack vs agreement §4


| Requirement               | Status     | Evidence                                                               |
| ------------------------- | ---------- | ---------------------------------------------------------------------- |
| Next.js 14 App Router     | ✅          | `package.json` → `next@14.2.5`                                         |
| React 18 + TS strict      | ✅          | `react@18.3.1`, `tsconfig.json` `strict: true`                         |
| Static export → FastAPI   | ✅          | `next.config.mjs` → `output: "export"`, `distDir: "../frontend"`       |
| Dark VDS tokens           | ⚠️ Partial | `globals.css` has Supabase palette + motion tokens; no `src/vds/` tree |
| TanStack Query            | ❌          | Not in `package.json`                                                  |
| Recharts                  | ❌          | Not in `package.json` (approved for S5+ trend widgets)                 |
| `@tanstack/react-virtual` | —          | Deferred per agreement                                                 |


### 1.2 Shell & routing vs agreement §5–§10


| Requirement                                | Status | Gap                                                                                                    |
| ------------------------------------------ | ------ | ------------------------------------------------------------------------------------------------------ |
| Engineering = **only** default landing     | ❌      | `page.tsx` defaults `activeTab` to `"overview"`                                                        |
| Retire overview tab + grade hero           | ❌      | Header shows `Executive grade ${reportGrade}`; overview renders `VulnerabilitiesTable` + `FleetHealth` |
| 9 static modes in sidebar                  | ❌      | Sidebar loads BFF tabs dynamically — currently 10 legacy tabs (see §3.2)                               |
| URL-addressable `?mode=&profile=&density=` | ❌      | No query-param routing                                                                                 |
| Profile / density controls                 | ❌      | Not present                                                                                            |
| localStorage per mode                      | ❌      | Not present                                                                                            |
| Loading/error boundaries                   | ❌      | Ad-hoc `loading` state only; no error boundaries                                                       |
| Keyboard shortcuts / ⌘K                    | ❌      | Not implemented (S10)                                                                                  |
| Responsive drawer breakpoints              | ❌      | Fixed 260px sidebar only                                                                               |


**Anti-patterns to retire in S1** (agreement §5.3, §7.4):


| Component                         | Disposition                                                           |
| --------------------------------- | --------------------------------------------------------------------- |
| `page.tsx` overview + grade fetch | Remove                                                                |
| `CTOScoreCard.tsx`                | Remove as hero; may become one Indicator Strip item later             |
| `VulnerabilitiesTable.tsx`        | Replace with mode security widgets; uses non-approved `/api/findings` |
| `FleetHealth.tsx`                 | Refactor to VDS + BFF ViewDTO; currently uses `/api/fleet` directly   |


### 1.3 Data layer vs agreement §4.3, §7


| Requirement                        | Status | Evidence                                                                                        |
| ---------------------------------- | ------ | ----------------------------------------------------------------------------------------------- |
| TanStack Query hooks at page level | ❌      | Raw `fetch()` in `page.tsx`, `DashboardShell`, `Sidebar`, `VulnerabilitiesTable`, `FleetHealth` |
| No `fetch()` inside widgets        | ❌      | `VulnerabilitiesTable`, `FleetHealth` violate                                                   |
| No `any` in TypeScript             | ❌      | `CTOScoreCard.tsx` (`metrics?: any`), `VulnerabilitiesTable.tsx` (`any[]`)                      |
| `React.memo` on every widget       | ❌      | No widget uses `React.memo`                                                                     |
| `WorkspaceWidgetProps<T>` contract | ❌      | Widgets use ad-hoc props                                                                        |
| Static SSRF-safe view URLs         | ✅      | `DashboardShell.tsx` switch + `view-routes.ts` (fixed in prior sprint)                          |
| Architecture import tests (TS)     | ❌      | No `widget-imports.test.ts`                                                                     |


### 1.4 Existing widget inventory


| File                 | Maps to catalog   | Notes                                        |
| -------------------- | ----------------- | -------------------------------------------- |
| `SummaryWidget.tsx`  | Partial           | Generic text panel                           |
| `KpiWidget.tsx`      | Partial           | Untyped label/value                          |
| `TrendWidget.tsx`    | Partial           | No Recharts; raw points list                 |
| `FleetHealth.tsx`    | FleetHealthWidget | Wrong data path (`/api/fleet`)               |
| `WidgetRenderer.tsx` | N/A               | Heuristic type dispatch; dumps JSON fallback |


**Widget coverage: 4 generic components / 65 catalog widgets = ~6% shell only, 0% catalog-aligned.**

### 1.5 VDS vs agreement §8


| Path                                                                  | Status           |
| --------------------------------------------------------------------- | ---------------- |
| `src/vds/tokens/`                                                     | ❌ Missing        |
| `src/vds/grammar/`                                                    | ❌ Missing        |
| `src/vds/primitives/` (WidgetFrame, Skeleton, EmptyState, ErrorState) | ❌ Missing        |
| `src/vds/components/` (EvidenceBadge, SeverityBadge)                  | ❌ Missing        |
| Explainability grammar §8.4                                           | ❌ No UI patterns |


---

## 2. BFF — `src/venruk/dashboard/server.py`

### 2.1 Approved endpoints (agreement §9.1)


| Endpoint                               | Present | Frontend uses           | Notes                                               |
| -------------------------------------- | ------- | ----------------------- | --------------------------------------------------- |
| `GET /api/workspace/dashboards`        | ✅       | ✅ Sidebar + Shell       | Returns legacy tab registry                         |
| `GET /api/workspace/view/{kind}`       | ✅       | ✅ Shell                 | Supports `density` query param; frontend ignores it |
| `GET /api/workspace/report`            | ✅       | ✅ page.tsx (grade hero) | Should feed Engineering hero, not header grade      |
| `GET /api/workspace/trends`            | ✅       | ❌                       | Available, unused                                   |
| `GET /api/workspace/persona/{persona}` | ✅       | ❌                       | Available, unused                                   |


### 2.2 Legacy / extra endpoints (do not expand in Face S1)

Present but **outside** agreement §9.1 — existing shell uses some incorrectly:

- `/api/findings`, `/api/metrics`, `/api/fleet` — used by legacy overview components
- `/api/workspace/copilot`, `/api/search`, `/api/explain`, `/api/impact`, runtime webhooks, platform APIs

**Rule:** No new BFF endpoints in S1 without approval. Prefer reshaping ViewDTO payloads on existing view/report routes.

### 2.3 API contract rules (agreement §9.2)


| Rule                        | Status                               |
| --------------------------- | ------------------------------------ |
| Cursor pagination on lists  | ❌ Not implemented on findings/search |
| RFC 9457 Problem Details    | ❌ Returns `{status, message}`        |
| `X-Content-Hash` on reports | ❌ Not set                            |
| Tenant Bearer auth          | ❌ Open local dev server              |
| Rate limit headers          | ❌                                    |


*Note: §9.2 targets full platform maturity. S1 can document deferrals; Foundation/enterprise hardening is parallel track, not Wave B.*

### 2.4 Composition seam (agreement §3.1, §13)


| Item                                          | Status                                                              |
| --------------------------------------------- | ------------------------------------------------------------------- |
| `src/venruk/platform/composition.py`          | ❌ **Missing**                                                       |
| `WorkspaceCompositionStrategy` protocol       | ❌                                                                   |
| `StaticModeComposition` with WIDGETS.md lists | ❌                                                                   |
| BFF wired through composition strategy        | ❌ Uses `FaceService().render_view()` → `ProjectionBuilder` directly |
| `test_composition_strategy_green.py`          | ❌                                                                   |


**Existing related code (keep, refactor in S1):**

- `ProjectionRegistry` + `TAB_WIDGET_CATALOG` — legacy 10-tab model
- `ProjectionBuilder` — builds ViewDTO per `ViewKind` (~3–5 generic widgets per view)

---

## 3. Mode registry alignment

### 3.1 Agreement §5.1 — nine Face modes


| Mode ID       | Required  | BFF tab today             | ViewKind routed            |
| ------------- | --------- | ------------------------- | -------------------------- |
| `engineering` | ✅ default | `engineering`             | `engineering`              |
| `executive`   | ✅         | `overview` (wrong id)     | `executive`                |
| `security`    | ✅         | `security`                | `security`                 |
| `platform`    | ✅         | `architecture` (wrong id) | `platform`                 |
| `fleet`       | ✅         | — **missing tab**         | `fleet` (view exists)      |
| `repository`  | ✅         | `repository`              | `repository`               |
| `compliance`  | ✅         | — **missing tab**         | `compliance` (view exists) |
| `trends`      | ✅         | — **missing tab**         | `trends` (view exists)     |
| `benchmarks`  | ✅         | `benchmarks`              | `trends` (shared ViewKind) |


### 3.2 Tabs to retire (2031 / legacy — agreement §3.2)


| Tab ID           | Label          | Action                                         |
| ---------------- | -------------- | ---------------------------------------------- |
| `overview`       | Overview       | Replace with `executive`; remove grade landing |
| `technical_debt` | Technical Debt | Absorb into Engineering widgets (Batch A/C)    |
| `workflow`       | Workflow       | Deferred — not in 9 Face modes                 |
| `ai`             | AI             | Deferred to 2031                               |
| `insights`       | Insights       | Deferred to 2031                               |


### 3.3 ViewKind enum (`projections/models.py`)

Backend supports: `executive`, `engineering`, `security`, `platform`, `fleet`, `repository`, `trends`, `compliance`, `policy`, `pull_request`.

- `policy` / `pull_request` — persona/PR surfaces, not Face sidebar modes.
- No dedicated `benchmarks` ViewKind — agreement maps benchmarks → trends view or needs separate kind in S1 design decision.

---

## 4. Snapshot & ScanReport data

### 4.1 Store health


| Asset                                 | Status                                                          |
| ------------------------------------- | --------------------------------------------------------------- |
| `.venruk/store/snapshots/latest.json` | ✅ Points to `snapshot.aff99a882b8240a6`                         |
| Snapshot payload                      | ✅ Rich canonical workspace (21 findings, grade B, block status) |
| Trend store                           | ✅ `trends.jsonl` + risk series in ScanReport                    |
| Event log                             | ✅ Present                                                       |


### 4.2 Engineering hero DTO gap (agreement §6.1)

Dogfood reference (`scripts/venruk_dashboard.py --face`) renders:

1. Engineering Brief
2. Decision Queue (top 5)
3. Risk Delta
4. Indicator Strip (4 named indicators — **not** composite grade hero)

**ScanReport / intelligence layer** (`docs/engineering/face_scan_report.json`):


| Block                            | In ScanReport?                                 | In Engineering ViewDTO?                            |
| -------------------------------- | ---------------------------------------------- | -------------------------------------------------- |
| `engineering_brief`              | ✅ `intelligence.engineering.engineering_brief` | ❌ Not exposed as widget                            |
| `decision_queue`                 | ✅ `intelligence.recommendations` / delivery    | ⚠️ Partial — generic `recommendations` widget blob |
| `risk_delta`                     | ✅ `intelligence.risk.risk_delta`               | ❌ Not exposed                                      |
| `indicator_strip` (4 indicators) | ❌ No structured DTO                            | ❌ Executive view leads with `cto_score` KPI        |


**S1/S5 implication:** Batch A needs projection work to emit typed DTOs for the 4-block hero before React widgets can comply. This is **Face projection work**, not Wave B or Gen 5.

### 4.3 Profile redaction (agreement §6.2)

- Redaction happens at ScanReport generation (`ReportProfile` in BFF `/api/workspace/report?profile=`).
- Frontend does not pass profile today (except executive grade fetch in header).
- **Gap:** Shell must thread `profile` + `density` through query hooks and BFF calls.

### 4.4 Canonical vs derived (agreement §2.3)


| Check                                | Status                                                                       |
| ------------------------------------ | ---------------------------------------------------------------------------- |
| Snapshot is canonical SSOT           | ✅                                                                            |
| ViewDTO/widgets derived at read time | ✅ `ProjectionBuilder`                                                        |
| ScanReport has no widgets            | ✅ `test_face_architecture.py`                                                |
| Frontend stores grade in React state | ⚠️ `reportGrade` in `page.tsx` — display-only cache OK, but violates hero IA |


---

## 5. Widget catalog vs implementation

Source: [WIDGETS.md](./WIDGETS.md) — **65 widgets**, 9 mode compositions.


| Batch     | Target                                           | React impl | Projection impl  |
| --------- | ------------------------------------------------ | ---------- | ---------------- |
| A (S5–S6) | Engineering hero + Security core (18)            | 0          | ~5 generic types |
| B (S7)    | Executive · Repository · Platform · Fleet (18)   | 0          | partial          |
| C (S7)    | Quality · Delivery · Compliance (15)             | 0          | minimal          |
| D (S8)    | AI · Explainability · Portfolio · Benchmark (14) | 0          | minimal          |


**ProjectionBuilder** today emits 8 generic `WidgetType` values (`kpi`, `trend`, `summary`, …), not catalog `widget_id`s (`engineering-brief`, `decision-queue`, …).

**WidgetRegistration metadata** (agreement §7.1) — not implemented in registry.

---

## 6. Tests & CI vs agreement §11


| Gate                                      | Target sprint | Status                                                       |
| ----------------------------------------- | ------------- | ------------------------------------------------------------ |
| `test_face_architecture.py` (P0)          | Done          | ✅ 10 tests — workspace, snapshot, ScanReport, cache, persona |
| `test_composition_strategy_green.py`      | S1            | ❌                                                            |
| `test_layer_imports_green.py` / `_red.py` | S2            | ❌                                                            |
| `test_scan_report_determinism_green.py`   | S2            | ❌                                                            |
| `test_profile_redaction_green.py`         | S2            | ❌                                                            |
| `widget-imports.test.ts`                  | S2            | ❌                                                            |
| ESLint `React.memo` rule                  | S5+           | ❌                                                            |
| axe-core / Lighthouse                     | S10           | ❌                                                            |


---

## 7. What is already good (do not rewrite)

1. **Face pipeline** — `FaceService` + P0 tests pass architecture freeze rules.
2. **SSRF-safe view fetching** — static switch in `DashboardShell.tsx`.
3. **Next.js enhance-in-place** — correct stack; build pipeline wired.
4. **Dark theme baseline** — `globals.css` tokens align with VDS §8.2 starting point.
5. **ViewKind parity** — TS `VIEW_KINDS` aligned with Python enum (minus benchmarks naming).
6. **ScanReport sample** — real data available for dogfooding (`face_scan_report.json`).

---

## 8. S1 work order (recommended — no Wave B / PQP / Gen 5)

Priority order after this audit:


| #   | Work item                                                                                        | Layer        | Blocks                      |
| --- | ------------------------------------------------------------------------------------------------ | ------------ | --------------------------- |
| 1   | Create `platform/composition.py` — protocol + `StaticModeComposition` from WIDGETS.md mode lists | Python       | 2031 upgrade path, registry |
| 2   | Replace `ProjectionRegistry` defaults with 9 Face modes; remove AI/Insights/Overview             | Python + BFF | Sidebar truth               |
| 3   | Add `WorkspaceModeRegistry` + URL query routing; Engineering default landing                     | React        | Shell IA                    |
| 4   | Remove grade hero + overview tab; delete direct `/api/findings` + `/api/fleet` from page         | React        | Agreement §5.3              |
| 5   | Add `@tanstack/react-query` + hooks for approved BFF routes only                                 | React        | Data layer                  |
| 6   | Scaffold `src/vds/` — tokens re-export from globals + WidgetFrame + Skeleton/Empty/Error         | React        | Widget batches              |
| 7   | Thread `profile` + `density` to BFF; localStorage persistence                                    | React + BFF  | Persona gates               |
| 8   | `test_composition_strategy_green.py`                                                             | Tests        | S1 gate                     |


**Defer to S5 (Batch A):** Engineering hero projection DTOs + 18 React widgets + Recharts install.

---

## 9. S1 decisions (approved 2026-06-29)

1. **Benchmarks ViewKind** — add dedicated `ViewKind.BENCHMARKS` (not shared with trends).
2. **Policy view** — persona-only; hidden from Face sidebar.
3. **§9.2 API hardening** — deferred to Foundation Sprint; S1 must not break existing BFF endpoints.
4. **StaticModeComposition** — wraps `ProjectionBuilder` (selection layer only; builder preserved).

---

## 10. Sign-off


| Role                | S0 audit reviewed | Date       | Approved |
| ------------------- | ----------------- | ---------- | -------- |
| Product (Manu)      | ✅                 | 2026-06-29 | ✅        |
| Frontend lead       | ✅                 | 2026-06-29 | ✅        |
| Principal Architect | ✅                 | 2026-06-29 | ✅        |


**Next step:** S1 complete — proceed to S2 architecture CI when ready (still **no** Wave B, PQP, Gen 5).

---

*Generated by Face S0 gap audit — read-only, 2026-06-29.*