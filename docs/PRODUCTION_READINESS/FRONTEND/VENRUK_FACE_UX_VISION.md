# Venruk Face UX Vision

**Status:** Design reference — pre-implementation  
**Owner:** Frontend / Product  
**Date:** 2026-07-17 (addendum A/B: 2026-07-17)  
**Companion:** `02_FRONTEND_ARCHITECTURE.md`, `03_FRONTEND_DESIGN_SYSTEM.md`, mock library in `./mocks/`  
**Build registry:** [`MOCK_REGISTRY.json`](./MOCK_REGISTRY.json) · [`MOCK_REGISTRY.md`](./MOCK_REGISTRY.md) — machine-readable specs for all 39 mocks (regenerate: `uv run python scripts/engineering/build_mock_registry.py`)

---

## North star

Venruk is a **CTO-in-a-box**: calm density, intelligence visible, human-first, action-native.

| Principle | Meaning in UI |
|-----------|---------------|
| Calm density | High information without noise; 8pt grid, subtle glass, no chart junk |
| Intelligence visible | AI explanation, confidence, evidence — never a black box |
| Human-first | Reviewer load, bus factor, ownership are first-class (People) |
| Action-native | Every finding routes to fix, suppress, ticket, or approve — not read-only |
| Future chrome | Motion communicates state (scan, graph focus, execution) — never decorative |

**Not:** a reporting portal, checkbox compliance theater, or BI dashboard clone.

---

## Navigation model (three layers)

Venruk uses **three navigation layers** so the sidebar stays clean while depth scales.

```
Layer 1 — Platform workspaces (sidebar, 6 items)
  Home · Engineering · Execution · Knowledge · Organization · Settings

Layer 2 — Face modes (mode switcher; Engineering + Home only)
  Engineering · Executive · Security · Platform · Fleet · Repository
  · Compliance · Workflow · Trends · Benchmarks

Layer 3 — Drill-down surfaces (routes, drawers, tabs — not sidebar items)
  Project overview · Scan history · Copilot finding detail · Reports gallery
  · People (org sub-nav) · Architecture graph (Repository mode, not top-level nav)
```

**Rule:** Architecture lives as **Repository face mode** (graph + layer health), not a separate sidebar item. It should feel like its own world without adding nav clutter.

**Rule:** Copilot finding detail is a **shared drill-down** — reachable from Engineering Decision Queue, Security, Architecture graph nodes, Execution queue, and Project overview. Same shell, context-aware breadcrumb.

**Code alignment today:**

- Platform routes: `workspace-platform-routes.ts` — `home`, `engineering`, `execution`, `knowledge`, `organization`, `settings`
- Face modes: `workspace-modes.ts` — ten modes; `showsFaceModes: true` only on `engineering` (and optionally `home` briefing)

---

## Product map (customer-facing)

```
Home (mission control)
  → Engineering (brief, security, architecture-as-repository-mode)
  → Execution (approve-gated fixes)
  → Knowledge (passport, publish)
  → Organization (portfolio + fleet + projects + reports)
       └── People (ownership, teams, reviewer load)  ← high differentiation
  → Platform mode (runtime, catalog) — face mode under Engineering
  → Settings

Drill-downs (any workspace)
  → /organization/projects          — all · org · solo · archived
  → /organization/projects/:slug      — project overview hub
  → /organization/projects/:slug/scans — scan history timeline
  → /findings/:id                     — Copilot finding intelligence (full page)
  → /organization/reports             — report gallery + schedule
  → /settings/integrations            — integration hub (ecosystem)
  → /settings/policies                — custom policy rules editor
```

### People as standout

Most tools ignore reviewer load and bus factor. Venruk makes **team health first-class**:

- Ownership coverage per repo and layer
- Reviewer queue depth vs capacity
- Bus-factor warnings on critical paths
- Links from People → Project overview → Engineering brief

---

## Full mock library (39 concepts)

All mocks live in `docs/PRODUCTION_READINESS/FRONTEND/mocks/`.  
**Implementation specs:** each mock has a full entry in [`MOCK_REGISTRY.json`](./MOCK_REGISTRY.json) (route, theme, layout, VDS components, BFF, motion, `display_when`).

| # | Concept | File | Layer | Primary sprint |
|---|---------|------|-------|----------------|
| 1 | Home — mission control | `venruk-dashboard-mock-home-mission-control.png` | Workspace | P-02 ✓ |
| 2 | Engineering — Obsidian Glass (default) | `venruk-dashboard-mock-obsidian-glass.png` | Face mode | P-03 ✓ |
| 3 | Security mode | `venruk-dashboard-mock-security-mode.png` | Face mode | P-03 / P-05 |
| 4 | Architecture intelligence (Repository mode) | `venruk-dashboard-mock-architecture-intelligence.png` | Face mode | P-05 |
| 5 | Executive summary (dark) | `venruk-dashboard-mock-executive-summary.png` | Face mode | P-05 |
| 6 | Executive Paper (full light) | `venruk-dashboard-mock-executive-paper-light.png` | Theme variant | P-05 |
| 7 | Executive Paper + dark sidebar hybrid | `venruk-dashboard-mock-executive-paper-dark-sidebar.png` | Theme variant | P-05 |
| 8 | Execution workspace | `venruk-dashboard-mock-execution-workspace.png` | Workspace | P-04 ✓ W1 |
| 9 | Knowledge workspace | `venruk-dashboard-mock-knowledge-workspace.png` | Workspace | P-05 |
| 10 | Organization — portfolio | `venruk-dashboard-mock-portfolio-organization.png` | Workspace | P-05 / P-08 |
| 11 | People & teams | `venruk-dashboard-mock-people-teams.png` | Org sub-surface | **P-05+** |
| 12 | Platform operations | `venruk-dashboard-mock-platform-operations.png` | Face mode | P-06 / P-07 |
| 13 | Reports | `venruk-dashboard-mock-reports.png` | Org sub-surface | **P-05+** |
| 14 | Organization projects (org + solo) | `venruk-dashboard-mock-organization-projects.png` | Org sub-surface | **P-05+** |
| 15 | Project overview | `venruk-dashboard-mock-project-overview.png` | Drill-down | **P-05+** |
| 16 | Scan history | `venruk-dashboard-mock-scan-history.png` | Drill-down | **P-03+** |
| 17 | Compliance mode | `venruk-dashboard-mock-compliance-mode.png` | Face mode | P-08 |
| 18 | Trends mode | `venruk-dashboard-mock-trends-mode.png` | Face mode | **P-05+** |
| 19 | Copilot finding detail | `venruk-dashboard-mock-copilot-finding-detail.png` | Drill-down | **P-04 W2+** |
| 20 | Workflow mode | `venruk-dashboard-mock-workflow-mode.png` | Face mode | P-04 / P-08 |
| 21 | Integration hub (Editor Gray) | `venruk-dashboard-mock-integration-hub-editor-gray.png` | Settings sub-surface | P-08 |
| 22 | Policy rules editor (Editor Gray) | `venruk-dashboard-mock-policy-rules-editor-editor-gray.png` | Settings sub-surface | P-06 / P-08 |
| 23 | Day One onboarding wizard | `venruk-dashboard-mock-onboarding-wizard.png` | Global overlay | P-05 / P-09 |
| 24 | Command palette (`Cmd+K`) | `venruk-dashboard-mock-command-palette.png` | Global overlay | P-05 |
| 25 | Notifications center | `venruk-dashboard-mock-notifications-center.png` | Global panel | P-05 |
| 26 | PR Review surface | `venruk-dashboard-mock-pr-review-surface.png` | Engineering sub-surface | P-05 |
| 27 | Blueprint viewer | `venruk-dashboard-mock-blueprint-viewer.png` | Knowledge drill-down | P-05 |
| 28 | Passport viewer | `venruk-dashboard-mock-passport-viewer.png` | Knowledge drill-down | P-05 |
| 29 | Benchmarks mode | `venruk-dashboard-mock-benchmarks-mode.png` | Face mode | P-05 stub / P-08 |
| 30 | **Billing & licensing admin** | `venruk-dashboard-mock-billing-admin.png` | Settings sub-surface | P-08 |
| 31 | **RBAC roles editor** | `venruk-dashboard-mock-rbac-roles-editor.png` | Settings sub-surface | P-08 |
| 32 | **Audit center** | `venruk-dashboard-mock-audit-center.png` | Settings sub-surface | P-08 |
| 33 | **SSO / auth admin** | `venruk-dashboard-mock-sso-auth-admin.png` | Settings sub-surface | P-08 |
| 34 | **Webhooks & alerting** | `venruk-dashboard-mock-webhooks-alerting.png` | Settings sub-surface | P-08 |
| 35 | **General Copilot chat** | `venruk-dashboard-mock-copilot-chat.png` | Global panel | P-05 / P-06 |
| 36 | **Suppression rule manager** | `venruk-dashboard-mock-suppression-manager.png` | Settings sub-surface | P-06 |
| 37 | **API keys portal** | `venruk-dashboard-mock-api-keys-portal.png` | Settings sub-surface | P-08 |
| 38 | **Plugin marketplace** | `venruk-dashboard-mock-plugin-marketplace.png` | Settings sub-surface | Post-GA |
| 39 | **Mobile / tablet responsive** | `venruk-dashboard-mock-mobile-tablet-responsive.png` | Responsive spec | P-09 |

---

## Page hierarchy (expanded)

```
/
├── Home
│   ├── Mission hero (posture + next actions)
│   ├── Recent activity
│   └── Quick mode links → Engineering?mode=…
│
├── /engineering?mode={faceMode}
│   ├── engineering      — Engineering brief + widget grid
│   ├── executive        — Boardroom summary
│   ├── security         — Threat + vuln posture
│   ├── platform         — Runtime + catalog
│   ├── fleet            — Multi-repo fleet (org context)
│   ├── repository       — Architecture graph + layer health  ← "Architecture world"
│   ├── compliance       — Framework controls ↔ findings
│   ├── workflow         — CI gates + remediation pipelines
│   ├── trends           — Grade trajectory + velocity
│   └── benchmarks       — Peer / baseline comparisons
│
├── /execution
│   ├── Queue (approve-gated)
│   ├── Sessions / timeline
│   └── Fix suggestions → links to /findings/:id
│
├── /knowledge
│   ├── /passport            — repository passport viewer
│   ├── /blueprints/:id      — blueprint document viewer
│   └── Publish / export
│
├── /engineering/reviews     — PR review surface (or tab under Engineering)
│
├── /notifications           — notifications center (also header slide-over)
│
├── /organization
│   ├── Portfolio (fleet health rollup)
│   ├── /projects          — All · Organization · Solo · Archived
│   ├── /projects/:slug    — Project overview hub
│   │   ├── Overview (default tab)
│   │   ├── Scan history   — or /projects/:slug/scans
│   │   └── Settings
│   ├── People             — Ownership, teams, reviewer load
│   └── /reports           — Gallery + schedule + compliance packs
│
├── /findings/:id          — Copilot finding intelligence (full page)
│   └── Drawer variant @ ≥1280px from queue (same content, narrower code pane)
│
├── /copilot               — general AI chat (also persistent side panel)
│
└── /settings
    ├── /integrations        — ecosystem hub (GitHub, Jira, scanners, …)
    ├── /policies            — custom policy rules editor
    ├── /suppressions        — fleet-wide suppression rules
    ├── /billing             — licensing & tier limits (org admin)
    ├── /roles               — RBAC editor
    ├── /audit               — audit center
    ├── /security            — SSO / OIDC / session policy
    ├── /webhooks            — webhooks & alerting
    ├── /api-keys            — developer portal
    ├── /marketplace         — plugin marketplace
    └── /appearance          — global theme + density
```

### Entry flows

| User intent | Entry | Lands on |
|-------------|-------|----------|
| "How is the org?" | Organization → Portfolio | Fleet rollup |
| "Pick a repo" | Organization → Projects | Filter org/solo |
| "How is venruk doing?" | Projects → venruk | Project overview |
| "What changed in scans?" | Project overview → Scan history | Timeline + compare |
| "Fix this finding" | Decision queue → finding | Copilot detail → Execution |
| "Board deck" | Engineering → Executive OR Reports | Export |
| "SOC2 gap" | Engineering → Compliance | Control mapping |
| "Who owns auth?" | Organization → People | Ownership graph |

---

## Hero widget per workspace / mode

One **hero** per surface — the single thing the eye rests on first.

| Surface | Hero widget | Data source (conceptual) |
|---------|-------------|--------------------------|
| **Home** | Posture ring + "Next 3 actions" | Latest scan + decision queue depth |
| **Engineering** | Engineering brief strip (grade, delta, critical count) | `engineering_brief` widget |
| **Executive** | Health narrative + risk headline | Summarized findings, trend sparkline |
| **Security** | Attack surface map / critical vuln stack | Security scanners + SARIF |
| **Repository (Architecture)** | Interactive layer graph (focusable) | Architecture intelligence graph |
| **Platform** | Runtime health + catalog freshness | Platform scan + deps |
| **Fleet** | Org-wide grade heatmap | Portfolio aggregator |
| **Compliance** | Framework score ring + failing controls | Compliance mapping engine |
| **Workflow** | Pipeline flow (scan → approve → fix → verify) | Workflow runs + gates |
| **Trends** | 90-day grade trajectory (large line) | Historical scan store |
| **Benchmarks** | Overall percentile ring + peer bars | Benchmark dataset |
| **Notifications** | Unread inbox grouped by time | Notification service |
| **PR Review** | Selected PR intelligence summary | PR review BFF |
| **Blueprint viewer** | Readable doc with TOC | Blueprint generator |
| **Passport viewer** | Completeness ring + identity grid | Passport service |
| **Execution** | Approval queue with session status | Execution BFF |
| **Knowledge** | Passport completeness + publish status | Knowledge graph |
| **Organization portfolio** | Fleet health grid | Enterprise portfolio API |
| **Projects list** | Searchable project table with org/solo badges | Fleet repos + workspace registry |
| **Project overview** | Project hero strip (grade, findings, languages) | Per-repo scan snapshot |
| **Scan history** | Vertical timeline with compare selector | Scan store / SSE history |
| **People** | Reviewer load vs capacity + bus factor | Ownership + activity signals |
| **Reports** | Report card gallery + schedule panel | Export service |
| **Copilot finding** | Three-column: AI analysis · code · action rail | Finding + remediation BFF |
| **Settings — Integrations** | Ecosystem health rail + connected services grid | Integration catalog API |
| **Settings — Policies** | Rule list + NL editor + live preview | `venruk.governance` |
| **Settings — Appearance** | Theme picker (4 options) + density | User prefs store |

---

## Theme system — four themes, one global choice

Venruk ships **exactly four themes**. The user (or org default) picks **one theme for the entire dashboard** — themes do **not** change per page visit.

| # | Theme | ID | Canvas | Surfaces | Accent | Character |
|---|-------|-----|--------|----------|--------|-----------|
| 1 | **Obsidian Glass** (default) | `obsidian` | `#0b0f14` | glass `#141a22` | cyan `#5ac8fa` | Premium intelligence product |
| 2 | **Executive Paper** | `executive-paper` | `#F1F5F9` | white `#FFFFFF` | teal `#0F766E` | Boardroom / export |
| 3 | **Dark-sidebar hybrid** | `executive-hybrid` | `#F1F5F9` content | white cards | teal `#0F766E` | Executive content + **dark nav continuity** (`#000` / `#0a0a0a` sidebar) |
| 4 | **Editor Gray** | `editor-gray` | `#1e1e1e` | `#2d2d2d` / sidebar `#252526` | blue `#3794ff` | Cursor / VS Code dark — flat, familiar, low glare |

### Editor Gray tokens (theme 4)

Aligned with VS Code Dark+ / Cursor defaults — neutral gray, not purple/indigo.

| Token | Value | Maps to |
|-------|-------|---------|
| `--bg-canvas` | `#1e1e1e` | editor.background |
| `--bg-sidebar` | `#252526` | sideBar.background |
| `--bg-surface` | `#2d2d2d` | panel background |
| `--border-default` | `#3c3c3c` | widget border |
| `--text-primary` | `#cccccc` | foreground |
| `--text-muted` | `#858585` | descriptionForeground |
| `--accent-primary` | `#3794ff` | focus / links / primary button |
| `--semantic-success` | `#4ec9b0` | healthy / connected |
| `--semantic-warning` | `#cca700` | high / expiring |
| `--semantic-critical` | `#f14c4c` | critical / failed |

**Best for:** developers who live in IDE/terminal all day; Settings, Integrations, Policy editor admin surfaces feel native. Also valid as **global** theme for entire product.

### Theme policy

| Rule | Behavior |
|------|----------|
| **Global scope** | One `theme` pref in Settings → Appearance applies to all workspaces |
| **Profile ≠ theme** | `profile=executive` changes density/widgets; may *suggest* Executive Paper on first visit, never auto-switch per route |
| **Fixed exceptions** | Code pane + architecture graph always use dark syntax colors; PDF export preview forces light canvas |
| **Org default** | Enterprise can set default theme for new users; individual override allowed |
| **No per-page themes** | Integrations does not use a different palette than Engineering — same four themes everywhere |

### When to recommend which (onboarding hints only)

| Persona / context | Suggested theme |
|-------------------|-----------------|
| Daily engineer, scan + fix | Obsidian Glass or Editor Gray |
| Tech lead, trends + fleet | Obsidian Glass |
| CTO / board export | Executive Paper or Dark-sidebar hybrid |
| Long IDE sessions, admin config | Editor Gray |

---

## Motion rules

Motion communicates system state — aligned with `03_FRONTEND_DESIGN_SYSTEM.md`.

| Event | Motion | Duration | Easing |
|-------|--------|----------|--------|
| **Scan started** | Subtle pulse on scan button + hero grade ring | 1.2s loop until complete | ease-in-out |
| **Scan progress (SSE)** | Progress arc on hero; widget skeleton → fade-in populate | per event | ease-out |
| **Scan complete** | Ring snap to new grade; single haptic-style scale 1→1.02→1 | 400ms | spring |
| **Graph node focus** | Camera pan + dim non-neighbors 40%; edge highlight cyan | 300ms | ease-out |
| **Graph layer expand** | Accordion height + child nodes stagger 50ms | 250ms | ease-out |
| **Finding drawer open** | Slide from right 24px + backdrop 0→40% | 200ms | ease-out |
| **Copilot "thinking"** | Three-dot pulse in analysis panel only | until stream done | — |
| **Remediation approved** | Action rail button → checkmark morph; queue card slides out | 350ms | spring |
| **Execution job running** | Timeline node breathing border | loop | ease-in-out |
| **Tab switch (org projects)** | Cross-fade content 150ms; no slide | 150ms | linear |
| **Theme switch** | CSS variables cross-fade 200ms | 200ms | ease |

**Reduced motion:** `prefers-reduced-motion: reduce` disables pulse/loop; keep instant state swaps.

---

## Surface designs (new batch)

### Reports (`/organization/reports`)

**Purpose:** Export center — not a duplicate of Executive mode. Schedule and compliance packs live here.

**Layout:**

- Filter chips: All · Security · Architecture · Executive · Compliance · Custom
- Card grid: thumbnail, title, last generated, format badge (PDF/HTML/SARIF)
- Actions per card: Download · Regenerate · Schedule
- Right rail: Schedule panel (weekly executive email, format dropdown)

**Hero:** Latest executive summary card expanded with mini PDF preview.

**Backend hooks:** Existing export/report services; schedule = new thin job API.

---

### Organization projects (`/organization/projects`)

**Purpose:** Fleet browser before drilling into a single repo.

**Layout:**

- Segmented tabs: **All** · Organization (N) · Solo (N) · Archived
- Search + sort: health grade, last scan, findings, owner team
- Row/card: name, org/solo badge (purple solo), health grade, finding counts, last scan, owner avatars
- Row click → `/organization/projects/:slug`

**Hero:** Count strip — "24 organization repos · 3 solo workspaces" + aggregate health.

**Differentiation:** Solo projects are visually distinct (badge, filter tab) — not buried in org list.

---

### Project overview (`/organization/projects/:slug`)

**Purpose:** Per-repo mission control — the hub before opening full Engineering workspace.

**Layout:**

- Breadcrumb: Organization › Projects › **{slug}**
- Hero strip: Health grade, total findings, critical count, languages %, last scan, branch
- Quick actions: Run scan · Open engineering · Export report · View passport
- Tabs: Overview (default) · Scan history · Settings
- Overview tab: mini engineering brief, recent decisions (3), architecture thumbnail → Repository mode, team owners

**Hero:** Project health strip with grade ring and delta since last scan.

**Navigation:** "Open engineering" deep-links to `/engineering?repo={slug}` (fleet context).

---

### Scan history (`/organization/projects/:slug/scans`)

**Purpose:** Audit trail for intelligence — git-history metaphor for scans.

**Layout:**

- Vertical timeline (left): date groups
- Event cards: scan_id, mode (quick/full), duration, findings delta, grade change, commit sha, trigger (manual/CI)
- Compare panel: "vs previous" diff summary (+resolved / +new)
- Filters: trigger, mode, date range

**Hero:** Most recent scan card highlighted with live compare dropdown.

**Motion:** New scan appends to timeline with slide-in; compare triggers cross-fade diff panel.

---

### Compliance mode (`/engineering?mode=compliance`)

**Purpose:** Framework readiness linked to real findings — not checkbox theater.

**Layout:**

- Score ring: overall % + per-framework cards (SOC2, GDPR, PCI, …)
- Control mapping table: control ID, status, linked findings count, evidence links
- Gap analysis callout: "N controls failing due to auth findings" → drill to findings
- Export compliance pack CTA

**Hero:** Overall compliance score ring with framework breakdown.

---

### Trends mode (`/engineering?mode=trends`)

**Purpose:** Data storytelling for leads — grade trajectory and team resolution.

**Layout:**

- Large line chart: health grade over 90d
- Stacked area: findings by severity over time
- Bar: resolution rate by team
- Insight cards: auto-generated deltas ("Critical down 23%")
- Range: 7d · 30d · 90d · 1y

**Hero:** 90-day grade trajectory chart.

---

### Workflow mode (`/engineering?mode=workflow`)

**Purpose:** Show Venruk in the CI/CD path — gates, pipelines, remediation flows.

**Layout:**

- Pipeline diagram: Scan → Analysis → Decision queue → Approval → Fix agent → Verify → Close
- Active workflow cards: PR gate blocked, auto-remediation pending, nightly schedule
- Gate config: require approval for critical, auto-fix low severity
- Recent runs table with status badges

**Hero:** Horizontal pipeline flow with active stage highlighted.

**Links:** Blocked gates → Execution queue; pending approval → `/execution`.

---

### Copilot finding intelligence (`/findings/:id`)

**Purpose:** The differentiated issue surface — AI analysis + repo truth + action rail.

**Layout (three columns ≥1280px):**

| Left — Copilot | Center — Code | Right — Actions |
|----------------|---------------|-----------------|
| Root cause analysis (streaming) | Snippet from repo, syntax highlighted, vulnerable lines marked | Vertical action stack |
| Attack vector explanation | Line numbers, copy, open in repo | Apply fix via CLI |
| Remediation steps (numbered) | Related files tabs | Approve remediation |
| Confidence + model badge | | Mark false positive |
| Similar findings (expandable) | | Suppress (reason required) |
| Link to architecture node | | Create Jira / Linear ticket |
| | | Copy SARIF / venruk command |
| | | Open in Execution |

**Drawer variant (<1280px or from queue):** Same content; code pane collapses to accordion.

**Hero:** Finding title + severity + `file:line` + confidence badge in sticky header.

**Action rail order (priority):**

1. Apply fix via CLI — shows `venruk fix …` command, copy + run in terminal hint
2. Approve remediation — routes to Execution (approve-gated)
3. Mark false positive — requires reason; feeds ML feedback
4. Suppress — scope: file/rule/repo; expiry optional
5. Create ticket — Jira/Linear/GitHub issue pre-filled from finding
6. Secondary: Copy SARIF, share link, view similar (3)

**Backend:** Remediation BFF, fix agent facade, execution routes (P-04); ticket integrations P-08.

---

### Integration hub (`/settings/integrations`)

**Purpose:** Single place to connect and monitor the engineering ecosystem (ADR-011 catalog).

**Mock:** `venruk-dashboard-mock-integration-hub-editor-gray.png` (Editor Gray — admin-native feel).

**Layout:**

- Category sections: Source Control · Issue Trackers · CI/CD · Scanners (OSS) · Notifications · Runtime
- Card per integration: logo, status (connected / warning / disconnected), last sync, Configure
- Right rail: Ecosystem health summary (connected count, warnings, critical failures)
- Top: search + Browse catalog

**Hero:** Ecosystem health rail with semantic status counts.

**Backend:** `docs/enterprise/INTEGRATION_CATALOG.md`; workflow publishers; OSS `--with` runners.

---

### Policy rules editor (`/settings/policies`)

**Purpose:** Custom gates, suppressions, and CI enforcement — distinct from per-finding suppress in Copilot.

**Mock:** `venruk-dashboard-mock-policy-rules-editor-editor-gray.png`.

**Layout:**

- Left: policy list with enable toggles
- Center: visual rule builder + code/JSON tab; natural-language input with AI parse
- Right: live preview ("would block N findings") + Test rule
- Bottom: version history + audit trail

**Hero:** Selected rule editor with NL → structured rule flow.

**Backend:** `venruk.governance` (`CIPolicyRule`, natural language policy); P-06 G-03 domain-scoped policy engine.

---

### Day One onboarding wizard (`/onboarding` overlay)

**Purpose:** Guide stranger → connect → scan → dashboard in **< 15 minutes** (`07_DAY_ONE_CUSTOMER_JOURNEY.md`).

**Mock:** `venruk-dashboard-mock-onboarding-wizard.png` (Obsidian Glass — first-run premium feel).

**Three steps:**

| Step | Title | Content | Success signal |
|------|-------|---------|----------------|
| 1 | **Connect** | GitHub/GitLab OAuth or CLI token; repo picker | "Connected in N seconds" |
| 2 | **First scan** | Live SSE progress ring + status lines | Scan complete → grade revealed |
| 3 | **Your dashboard** | Mini preview of Engineering brief + "Open dashboard" CTA | Lands on `/engineering` |

**Layout:**

- Full-screen overlay on dimmed shell (sidebar visible but inactive)
- Centered wizard card; stepper across top (1 · 2 · 3)
- Step 2 hero: circular progress ring + streaming status ("Mapping layers…", "Security analysis…")
- Skip for now (muted) — returns to empty-state Home, re-trigger from banner

**Motion:** Scan ring pulse (see Motion rules); step transitions cross-fade 200ms.

**Segment:** Solo users see single-repo path; org users may skip to fleet connect later.

---

### Command palette (`Cmd+K` / `Ctrl+K` overlay)

**Purpose:** Power-user navigation and actions — Raycast/Linear/VS Code quality.

**Mock:** `venruk-dashboard-mock-command-palette.png`.

**Trigger:** Global keyboard shortcut from any workspace; also Header search icon click.

**Layout:**

- Centered modal ~640px on blurred backdrop
- Fuzzy search input (top)
- Grouped results with category headers
- Keyboard hints footer: `↑↓` navigate · `↩` select · `esc` close

**Result categories:**

| Category | Examples |
|----------|----------|
| **Navigate** | Go to Security mode · Go to Project venruk · Scan history |
| **Actions** | Run full scan · Export report · Approve next fix |
| **Findings** | Jump to finding by title/rule (critical/high badges) |
| **Projects** | Switch repo context |
| **Recent** | Last 5 visited findings, scans, reports |

**Hero:** Search input + first highlighted result (cyan left border).

**Behavior:** `↩` navigates or executes; finding results open Copilot drawer/page; mode results set `?mode=` query.

**Backend:** Client-side index initially (routes + recent history); server search for findings in P-05+.

---

### Notifications center (header bell → slide-over / `/notifications`)

**Purpose:** Central inbox for scan completion, gate blocks, fixes, and integration warnings.

**Mock:** `venruk-dashboard-mock-notifications-center.png`.

**Layout:**

- Right slide-over panel (~400px) from any workspace; full page at `/notifications` on mobile
- Filter chips: Unread · Scans · Gates · Fixes · Integrations
- Grouped by Today / Yesterday
- Row: semantic icon, title, subtitle, timestamp, unread cyan left border
- Actions: Mark all read; row click → deep link (scan results, finding, execution queue)

**Hero:** Filtered unread list with semantic color coding (green scan, amber gate, red critical).

**Motion:** Slide-in from right 200ms; new notification subtle badge pulse on header bell.

---

### PR Review surface (`/engineering/reviews`)

**Purpose:** Day One PR review path — AI-assisted pull request intelligence (`07_DAY_ONE_CUSTOMER_JOURNEY.md` minute 50).

**Mock:** `venruk-dashboard-mock-pr-review-surface.png`.

**Layout:**

- Left: open PR list with checks status + finding count badges
- Main: selected PR — AI summary, inline findings linked to files, Copilot suggestion cards
- Files-changed tree; actions: Request changes · Approve · Open in GitHub · Run venruk review

**Hero:** Selected PR intelligence summary with finding stack.

**Links:** Finding rows → Copilot detail; suggestions → Execution approve flow.

---

### Blueprint viewer (`/knowledge/blueprints/:id`)

**Purpose:** Read generated blueprints (architecture review, security review, etc.) as polished documents.

**Mock:** `venruk-dashboard-mock-blueprint-viewer.png`.

**Layout:**

- Left TOC: Overview · Layer map · Dependencies · Risks · Recommendations
- Center: markdown-rich document reader with embedded diagrams
- Right rail: Export PDF · Share · Regenerate · Link to passport
- Version selector (v1, v2, latest)

**Hero:** Document title + executive summary lede.

---

### Passport viewer (`/knowledge/passport`)

**Purpose:** Shareable repository engineering identity — Venruk differentiated artifact.

**Mock:** `venruk-dashboard-mock-passport-viewer.png`.

**Layout:**

- Hero strip: repo identity, completeness ring (%), health grade, last updated
- Card grid: architecture snapshot, security summary, dependencies, ownership, compliance tags, scan sparkline, decisions
- Actions: Publish · Export · Share externally · Compare to fleet average

**Hero:** Completeness ring + identity strip.

---

### Benchmarks mode (`/engineering?mode=benchmarks`)

**Purpose:** Competitive intelligence — percentile vs fleet, industry, and self-history.

**Mock:** `venruk-dashboard-mock-benchmarks-mode.png`.

**Layout:**

- Hero: overall percentile ring (e.g. 62nd)
- Horizontal percentile bars by dimension (security, quality, architecture, delivery)
- Peer comparison table with trend arrows
- Radar chart with industry baseline overlay
- Insight callout cards; source selector: Fleet · Industry · Historical

**Hero:** Overall percentile ring + dimension breakdown.

**Note:** UI stub P-05; benchmark data fill P-08+.

---

### Billing & licensing admin (`/settings/billing`)

**Mock:** `venruk-dashboard-mock-billing-admin.png` (Editor Gray).

**Layout:** Current plan card · usage meters (repos, scans, API) · entitlements checklist · upgrade path · invoice history.

**Hero:** Plan tier + seat usage bar.

**Backend:** `enterprise.licensing` partial — P-08.

---

### RBAC roles editor (`/settings/roles`)

**Mock:** `venruk-dashboard-mock-rbac-roles-editor.png`.

**Layout:** Roles list · permission matrix per role · member assignment rail.

**Hero:** Selected role + permission summary sentence.

**Backend:** `trust.scopes` partial — P-08.

---

### Audit center (`/settings/audit`)

**Mock:** `venruk-dashboard-mock-audit-center.png`.

**Layout:** Filterable immutable log table · expandable event detail · export CSV/SIEM · retention policy.

**Hero:** 30-day event stats strip.

**Backend:** `trust.audit` partial — P-08.

---

### SSO / auth admin (`/settings/security`)

**Mock:** `venruk-dashboard-mock-sso-auth-admin.png`.

**Layout:** OIDC provider card · domain enforcement · session/MFA policy · login methods toggles.

**Hero:** Auth health score + OIDC connection status.

**Backend:** `sso_routes.py`, OIDC P-06/P-08.

---

### Webhooks & alerting (`/settings/webhooks`)

**Mock:** `venruk-dashboard-mock-webhooks-alerting.png`.

**Layout:** Endpoint table · add/edit form · event subscriptions · alert rules · delivery log.

**Hero:** Active webhooks with health status.

**Backend:** Wave B integrations — P-08.

---

### General Copilot chat (`/copilot` side panel)

**Mock:** `venruk-dashboard-mock-copilot-chat.png` (Obsidian Glass).

**Layout:** Persistent right panel or full page · chat thread with repo context chip · finding links · follow-up chips.

**Hero:** Latest Copilot answer with actionable links.

**Backend:** MCP server — P-05/P-06.

---

### Suppression rule manager (`/settings/suppressions`)

**Mock:** `venruk-dashboard-mock-suppression-manager.png`.

**Layout:** Active suppressions table (pattern, scope, expiry, count) · add from finding · fleet impact preview.

**Distinct from:** per-finding suppress in Copilot action rail; policy gates in `/settings/policies`.

**Backend:** P-06.

---

### API keys portal (`/settings/api-keys`)

**Mock:** `venruk-dashboard-mock-api-keys-portal.png`.

**Layout:** Keys table with scopes · create key flow (copy-once) · rate limits · OpenAPI/curl examples.

**Hero:** Create key CTA + docs link.

**Backend:** Partial — P-08.

---

### Plugin marketplace (`/settings/marketplace`)

**Mock:** `venruk-dashboard-mock-plugin-marketplace.png`.

**Layout:** Category sidebar · certified plugin cards · install/manage · search.

**Hero:** Featured plugin banner.

**Backend:** ENG-0810 — post-GA.

---

### Mobile / tablet responsive spec

**Mock:** `venruk-dashboard-mock-mobile-tablet-responsive.png`.

**Breakpoints:**

| Viewport | Nav | Grid | Notes |
|----------|-----|------|-------|
| **Mobile** `<768px` | Bottom tabs + hamburger | Single column stack | Copilot full-screen; drawer → full page |
| **Tablet** `768–1024px` | Icon sidebar | 2-column widgets | Mode switcher horizontal scroll (P-03 started) |
| **Desktop** `>1024px` | Full sidebar | 3–4 column virtualized grid | Default spec |

**Hero:** Side-by-side device comparison in one spec mock.

**Sprint:** P-09 polish pass.

---

## Sprint mapping (recommended)

| Sprint | Surfaces | Notes |
|--------|----------|-------|
| P-03 ✓ | Engineering, scan SSE, widget grid | Scan history tab can stub on project overview |
| P-04 W1 ✓ | Execution queue, timeline, fix cards | W2: finding drawer → full Copilot page |
| P-05 | Knowledge, Repository/Architecture mode, Trends, Projects list, Project overview, People | Largest UX expansion |
| P-06 | Platform mode depth, backend hardening | |
| P-07 | Cloud runtime surfaces | |
| P-08 | Compliance, Workflow gates, Reports schedule, Jira ticket | Enterprise buyer path |
| P-09 | Theme polish, Executive Paper export, motion QA | |
| P-10 | GA visual consistency pass | |

**Suggested P-05 breakdown:**

1. Organization sub-router (`/organization/projects`, `/people`, `/reports`)
2. Project overview + scan history (read-mostly; reuse fleet repos API)
3. Repository face mode shell (architecture graph hero)
4. Trends face mode (historical scan queries)
5. People surface (ownership widgets — differentiation)

**Suggested P-04 Wave 2:**

1. Copilot finding drawer → `/findings/:id` parity
2. Engineering → Execution bridge from action rail
3. CLI command generation from fix agent

---

## Widget ↔ route ownership

| Widget / panel | Primary route | Also appears on |
|----------------|---------------|-----------------|
| `engineering_brief` | `/engineering` | Project overview mini |
| `decision_queue` | `/engineering` | Home, Project overview |
| `architecture_graph` | `/engineering?mode=repository` | Project overview thumbnail |
| `execution_queue` | `/execution` | Workflow mode (blocked link) |
| `fleet_health` | `/organization` | Home |
| `project_table` | `/organization/projects` | — |
| `people_load` | `/organization/people` | Home (summary) |
| `report_gallery` | `/organization/reports` | — |
| `copilot_finding` | `/findings/:id` | Drawer from queue |
| `scan_timeline` | `/projects/:slug/scans` | Project overview tab |
| `compliance_score` | `/engineering?mode=compliance` | Reports (compliance pack) |
| `trend_grade` | `/engineering?mode=trends` | Executive mode sparkline |
| `integration_health` | `/settings/integrations` | Home (summary chip) |
| `policy_rules` | `/settings/policies` | Workflow mode (gate config link) |
| `notification_inbox` | `/notifications` | Header bell slide-over |
| `pr_review_panel` | `/engineering/reviews` | — |
| `blueprint_reader` | `/knowledge/blueprints/:id` | Knowledge workspace |
| `passport_identity` | `/knowledge/passport` | Project overview link |
| `benchmark_percentile` | `/engineering?mode=benchmarks` | Executive sparkline |
| `billing_usage` | `/settings/billing` | — |
| `rbac_matrix` | `/settings/roles` | — |
| `audit_log` | `/settings/audit` | — |
| `sso_health` | `/settings/security` | — |
| `webhook_endpoints` | `/settings/webhooks` | Workflow mode |
| `copilot_chat` | `/copilot` | Engineering side panel |
| `suppression_rules` | `/settings/suppressions` | Policies link |
| `api_keys` | `/settings/api-keys` | — |
| `marketplace_catalog` | `/settings/marketplace` | Integration hub |

---

## Addendum A — Customer segment matrix

**Two axes must stay separate:** billing **tier** (entitlements) vs customer **segment** (org size). Code gates tiers today (`widget-permissions.ts`, `workspace-mode-registry.ts`); segment adapts **navigation and defaults** — not yet implemented.

### Billing tiers (implemented)

| Tier | Face modes | Widgets blocked |
|------|------------|-----------------|
| community / free | 6 of 10 | Executive, fleet, advanced intel |
| pro | 8 of 10 | Fleet, advanced intel |
| team | 10 of 10 | Advanced intel only |
| business / enterprise | 10 of 10 | None |

### Customer segments (design target)

| Segment | Typical tier | Sidebar visible | Organization | People | Admin surfaces | Default landing | Hero |
|---------|--------------|-----------------|--------------|--------|----------------|-----------------|------|
| **Solo** | community / pro | Home · Engineering · Execution · Knowledge · Settings | Hidden or "My project" | Hidden | Integrations (GitHub) | `/engineering` | Engineering brief |
| **Small team** | pro / team | + Organization (Projects only) | Projects (2–5 repos) | Owners list | + Integrations hub | Project overview | Project health strip |
| **Medium** | team / business | Full 6 workspaces | Portfolio · Projects · Reports | Full People | + Policies · Webhooks | `/organization` or Engineering | Trends / Workflow |
| **Organization** | business / enterprise | Full + admin depth | Fleet · compliance packs | Reviewer load · bus factor | All Settings sub-routes | Organization portfolio | Fleet health |

### Segment detection (planned — P-05)

Derive segment from signals, not billing alone:

```
solo         → 1 repo AND no org tenant
small_team   → 2–10 repos OR org < 10 members
medium       → 11–50 repos OR multiple teams
organization → org tenant + fleet enabled + RBAC scopes
```

`useCustomerSegment()` should drive: sidebar item visibility, empty-state copy, Home hero variant, and whether Organization tab shows Portfolio vs Projects-only.

---

## Addendum B — Design gap tracker

**Status:** All identified gaps now have mocks (#1–39). No implementation until route + BFF spec per surface.

| Gap | Route | Mock |
|-----|-------|------|
| Onboarding / Day One wizard | `/onboarding` | ✅ #23 |
| Command palette | `Cmd+K` | ✅ #24 |
| Notifications center | `/notifications` | ✅ #25 |
| PR Review | `/engineering/reviews` | ✅ #26 |
| Blueprint viewer | `/knowledge/blueprints/:id` | ✅ #27 |
| Passport viewer | `/knowledge/passport` | ✅ #28 |
| Benchmarks mode | `?mode=benchmarks` | ✅ #29 |
| Billing & licensing | `/settings/billing` | ✅ #30 |
| RBAC roles editor | `/settings/roles` | ✅ #31 |
| Audit center | `/settings/audit` | ✅ #32 |
| SSO / auth admin | `/settings/security` | ✅ #33 |
| Webhooks & alerting | `/settings/webhooks` | ✅ #34 |
| General Copilot chat | `/copilot` | ✅ #35 |
| Suppression rules | `/settings/suppressions` | ✅ #36 |
| API keys portal | `/settings/api-keys` | ✅ #37 |
| Plugin marketplace | `/settings/marketplace` | ✅ #38 |
| Mobile / tablet patterns | responsive spec | ✅ #39 |
| Integration hub | `/settings/integrations` | ✅ #21 |
| Policy rules editor | `/settings/policies` | ✅ #22 |

### Mock batch history

| Batch | Items | Status |
|-------|-------|--------|
| Core workspaces + face modes | #1–20 | ✅ |
| Admin (integration, policy) | #21–22 | ✅ |
| Onboarding + power-user | #23–24 | ✅ |
| Product drill-downs | #25–29 | ✅ |
| Enterprise admin + responsive | #30–39 | ✅ |

**Design phase complete** — ready for P-05+ route-level implementation planning.

---

## Open decisions (for planning session)

1. **People** — top-level sidebar item vs Organization sub-nav? *Recommendation:* sub-nav under Organization with prominent tab; avoids sidebar bloat.
2. **Copilot** — always full page or drawer-first? *Recommendation:* drawer from queue at ≥1280px; full page for shared links and mobile.
3. **Solo projects** — separate workspace root or filter only? *Recommendation:* filter tab + badge; same overview route.
4. **Benchmarks mode** — GA or post-GA? *Recommendation:* stub in P-05; data fill P-08+.
5. **Theme count** — locked at **four**: Obsidian, Executive Paper, Dark-sidebar hybrid, Editor Gray. No indigo/slate-indigo variant.
6. **Segment vs tier** — implement `useCustomerSegment()` in P-05 alongside existing tier guards.

---

## References

- Platform workspaces: `src/venruk/dashboard/web/src/lib/workspace-platform-routes.ts`
- Face modes: `src/venruk/dashboard/web/src/lib/workspace-modes.ts`
- P-03 scan UX: `docs/PRODUCTION_READINESS/P-03/DAY_ONE_SCAN_UX.md`
- P-04 execution: `docs/PRODUCTION_READINESS/P-04/README.md`
- Master plan: `docs/PRODUCTION_READINESS/99_MASTER_PRODUCTION_SPRINT_PLAN.md`
