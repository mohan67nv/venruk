# Venruk — Go-to-Market Tiering Spec (v3: Reverse-Trial + Repo-Aligned)

Pre-launch draft. Goal: win developer trust and word-of-mouth first; let Enterprise pull the roadmap later rather than pushing it. Enterprise-grade capability already exists in the codebase (PC-05, SaaS, Autonomous/Gen5) — this spec deliberately keeps it *dormant behind a contact gate*, not deleted, so flipping it on later is a pricing-page change, not an engineering project.

**Product naming:** Use **Venruk AI** everywhere customer-facing (dashboard, CLI help, pricing page, docs). Do not use "Copilot" — that is a legacy/internal program id (PC-04) only in code until rename wiring lands.

---

## 1. Strategy in one paragraph

Devs won't pay a stranger before they trust the product, and they won't evangelize a product they've only seen a locked, teased version of. So the paywall's job right now isn't "extract revenue" — it's "get the product into as many hands as possible, let them feel the *entire* thing once, then give them a reason to keep the parts that hooked them." Free is generous and permanent. Trial is full-strength and time-boxed. Pro is what trial converts into. Enterprise doesn't exist yet as a self-serve tier — it exists as a form field that becomes real the day someone actually fills it out.

**Launch pricing posture:** Start at the **minimum credible price** — easy "why not" for a first try, room to raise list price after logos and case studies. Flat per-seat only; no usage-based line items at launch.

**Time to value:** Lead with **GitHub App install → first scan in minutes** (CLI optional). Venruk is not "index your whole org for a week then maybe review one PR" (Greptile-class tools). Position the breadth gap explicitly: scan + AI review + fix agent + Venruk AI + execution + knowledge publishing + org learning + DDE — adjacent comps cover one slice; Venruk covers the loop end-to-end.

---

## 2. Tier structure

### Free (forever, no card required)
The tier that gets installed on a whim and shared without hesitation.

- **Repos:** 2
- **Scanners:** full suite — secrets, SAST, quality, deps, arch, config, docker, k8s, tf, external
- **Scan profiles:** `developer`, `security`
- **Dashboard:** **Engineering workspace** — scan results, issues, security/quality views, DDE. Same shell as paid tiers; **no** portfolio, graph, blast-radius, attack-path, or executive/fleet widgets. Scan history is not artificially truncated (a 7-day cap on history erodes trust).
- **Engineering Face modes:** 6 of 10 in sidebar (tier limit); advanced/portfolio widgets within those modes remain gated (see §9).
- **AI Ask (Venruk AI):** 150 queries/month
- **Fix Agent (PC-03):** full validated patches shown; manual apply only (no `--create-pr`, no auto-apply)
- **Watch mode:** ✅, 1 repo, no SSE endpoint
- **Developer Delight Engine (roast/compliment/wrapped/celebrate):** **unlimited, always** — growth loop, never gate
- **Org Learning (PC-08):** ✅ repo-scoped (`venruk learn`, personal patterns from own scans)
- **Knowledge Publishing:** ❌
- **Execution / Venruk AI chat panel / Fleet / Trust exports:** ❌ on Free after trial; visible as ghost states if used during trial

### Reverse Trial (automatic, 21 days, every new signup, no card)
Not a separate purchasable tier — a state every account passes through once.

- **Everything in Pro, unlocked immediately on signup.** No feature tour needed; they just have it.
- Day 14: in-app note — "You've used [Fix Agent / Venruk AI / Execution / …] — here's what stays after your trial." Show *their own usage*, not generic marketing copy.
- Day 21: auto-downgrade to Free. No card was ever required, so nothing is charged and nothing breaks — CI gates, published docs, and prior scans stay readable, just frozen at Free capability going forward.
- Downgrade is soft: locked features show a "🔒 available in Pro — you used this Nov 3–24" ghost state rather than disappearing, so the value they already felt stays visible.

### Pro (self-serve, paid, what trial converts into)
- **Price (launch):** **$19/dev/month** billed annually, **$25/dev/month** billed monthly. Founding Dev: **$12/dev/month locked for life** (first 500 paid conversions — see §14).
- **Repos:** 10
- **AI Ask (Venruk AI):** 1,000/month
- **Fix Agent:** full apply + `--create-pr`
- **Venruk AI (PC-04):** ✅ chat, explain, recommend in dashboard + CLI
- **Execution Program (PC-06):** ✅ `execute`, `--auto`
- **Knowledge Publishing (PC-07):** blueprint, report, passport → markdown/html/pdf
- **Intelligence & Graph:** single-repo graph, attack-path, blast-radius, tech-debt
- **Adaptive composition:** ✅ intent-aware widget layout (same engine as Business/Enterprise; domain depth still tier-scoped)
- **Engineering Face modes:** 8 of 10 in sidebar
- **Org Learning (PC-08):** ✅ repo-scoped + cross-repo within account (up to repo limit)
- **PR/Release gates:** blocking
- **Support:** email

### Team (soft-launch later, not built out yet)
Keep as a **pricing-page row with "Coming soon"** — don't build enforcement now. When ≥15 Pro accounts hit repo/collab ceiling in a month, or ≥5 ask unprompted for fleet/multi-tenant exports, build Team billing — not before.

### Enterprise → **"Contact us"** (gate, not a tier page)
Everything under `product.enterprise`, SaaS/SSO, Autonomous (Gen5), due-diligence pack, compliance export, fleet auto-remediation. The feature flags already exist in the codebase — this tier is just:
1. A "Contact us for Enterprise" link on the pricing page (no self-serve checkout).
2. A short form: company size, repo count, compliance needs.
3. Manual flag-flip (`VENRUK_PRODUCT_ENTERPRISE=true` + `saas provision`) once a deal closes.

Don't build a self-serve Enterprise signup flow, SSO onboarding UI, or usage-based Enterprise billing until you have a signed deal or a qualified pipeline of 3+. It's expensive to build for a segment that doesn't exist yet, and every hour there is an hour not spent on the Free/trial experience that's actually acquiring users right now.

---

## 3. Feature matrix

| Capability | Free | Trial (21d) | Pro | Enterprise |
|---|---|---|---|---|
| Repos | 2 | Unlimited | 10 | Unlimited |
| All scanners | ✅ | ✅ | ✅ | ✅ |
| GitHub App (PR + repo hooks) | ✅ | ✅ | ✅ | ✅ + org policies |
| Watch mode | 1 repo | Unlimited | Unlimited | Unlimited + SSE |
| AI Ask (Venruk AI) | 150/mo | Unlimited | 1,000/mo | Unlimited (fair-use) |
| Fix Agent apply | Manual only | Full + PR | Full + PR | Full + bulk |
| Venruk AI (PC-04) | ❌* | ✅ | ✅ | ✅ |
| Execution (`execute`/`--auto`) | ❌* | ✅ | ✅ | ✅ + CI recovery |
| Knowledge Publishing | ❌* | ✅ | ✅ | ✅ + due-diligence |
| Graph / attack-path / blast-radius | ❌* | ✅ | ✅ | ✅ + cross-org |
| Org Learning (PC-08) | ✅ repo | ✅ | ✅ cross-repo | ✅ + fleet rollup |
| Adaptive composition | ❌ | ✅ | ✅ | ✅ |
| Fleet management | ❌ | ❌ | ❌ | ✅ |
| Trust/compliance exports | ❌ | ❌ | ❌ | ✅ |
| SSO / multi-tenant SaaS | ❌ | ❌ | ❌ | ✅ |
| Autonomous engineering (Gen5) | ❌ | ❌ | ❌ | ✅ |
| DDE (roast/wrapped/etc.) | ✅ Unlimited | ✅ | ✅ | ✅ |

\*After trial ends, Free keeps repo-scoped Org Learning and Engineering dashboard; rows marked ❌* show **ghost states** if the user touched them during trial.

**Org Learning:** Available on **all tiers**. Billing tier controls automation (Execution, Venruk AI quota, Publishing); **segment** controls org-wide rollup depth (see §10). Do not trial-gate learning — it is core to time-to-value after first scan.

---

## 4. Usage-cap mechanics (loose, cost-anchored, revisit monthly)

Same unit definitions as before, tuned looser since the goal now is adoption, not margin:

| Unit | Free cap | Notes |
|---|---|---|
| Scan | Unlimited | Compute cost per scan is low; don't cap the thing that makes the dashboard feel alive |
| AI Ask query | 150/mo | Generous but instrumented — #1 cost-to-serve line item |
| Fix Agent apply | Unlimited (manual only in Free) | Gating is on *automation* (PR creation), not on seeing the patch |
| Watch-mode hours | Unlimited, 1 repo | Cap by repo count, not hours, at this stage |
| Publish/export | N/A in Free | Locked entirely — cleanest "you're now a power user" trial signal |

**Soft-cap behavior:** at 80% of AI Ask quota, show a banner; at 100%, degrade to summary-only responses rather than hard error.

**No credit card anywhere in Free or Trial.** Card is only requested at the Pro upgrade moment itself.

---

## 5. Founding-member program (first ~90 days)

See **§14** for full mechanics. Summary: Founding Dev badge, **$12/mo locked for life** for first 500 **paid conversions**, Discord/community for demand signals, referral unlocks inside the product (+repo / +trial days, not cash discounts).

---

## 6. Growth loop

DDE outputs (`roast`, `wrapped`, `celebrate`) are inherently shareable artifacts. Treat them as marketing, not product:
- Make the shared output nicely formatted/brandable by default.
- No login wall to *view* a shared roast/wrapped link — only to generate one. Every view is a potential signup.

---

## 7. When to graduate to the old (Team/Enterprise self-serve) model

Concrete triggers — don't build ahead of these:
- **Team tier:** ≥15 Pro accounts have hit the repo/collab ceiling in the same month, or ≥5 have asked for fleet/org-wide exports unprompted.
- **Enterprise self-serve:** ≥3 signed or near-signed Enterprise deals via the contact form.
- Until then, run Enterprise deals manually (flag-flip + human onboarding).

---

## 8. Metrics to watch before tightening anything

| Metric | Signals |
|---|---|
| Trial → Pro conversion rate | Whether reverse trial is actually working |
| % of trial users who touch Fix Agent / Venruk AI / Execution at least once | Whether they're finding the "hook" features |
| Time to first scan (GitHub App install → dashboard green) | Whether onboarding delivers the promised speed vs index-first comps |
| AI Ask cost per Free user vs. per Pro user | Whether the 150/mo Free cap is sustainable |
| DDE share rate (shares per active user) | Whether the growth loop is loop-ing |
| Contact-us form submissions (Enterprise) | Signal to start building Team/Enterprise for real |

Revisit every cap and tier boundary after ~60–90 days of real telemetry.

---

## 9. Dashboard scope by tier (workspaces vs modes vs widgets)

Three layers — do not conflate them.

### Platform workspaces (sidebar col1)

Venruk ships **six platform workspaces** by product architecture (not a tier cap):

| # | Workspace | Maps to |
|---|-----------|---------|
| 1 | Home | Mission control, briefing |
| 2 | Engineering | Face modes, PR review, scan intelligence |
| 3 | Execution | Remediation queue, PC-06 |
| 4 | Knowledge | Library, publishing, PC-07 |
| 5 | Organization | Portfolio, projects, people, PC-08 rollup |
| 6 | Settings | Profile, GitHub App, billing, policies |

**Solo segment** hides **Organization** → **five** workspaces visible. That is **segment policy**, not Free tier punishment. Adding a second repo or joining a team tenant can reveal Organization without upgrading tier.

### Engineering Face modes (sidebar col2 under Engineering)

Ten modes exist; tier controls how many appear in navigation (`workspace-mode-registry.ts`):

| Tier | Modes in sidebar | Notes |
|------|------------------|-------|
| Free / community | 6 of 10 | First six catalog slots |
| Pro | 8 of 10 | |
| Team / business / enterprise | 10 of 10 | |

Mode visibility ≠ widget entitlement. Free may list a mode while **widget-permissions** hides executive/fleet/advanced-intel widgets inside it.

### Widget / intelligence classes

| Class | Free | Trial | Pro | Enterprise |
|-------|------|-------|-----|------------|
| Core engineering widgets (issues, scans, quality, security) | ✅ | ✅ | ✅ | ✅ |
| Graph / blast-radius / attack-path | ❌ | ✅ | ✅ | ✅ + cross-org |
| Executive / fleet portfolio widgets | ❌ | ❌ | ✅ (fleet at Team+) | ✅ |
| Adaptive composition (layout) | ❌ | ✅ | ✅ | ✅ |
| Platform intel domains (backend) | base 4 | Pro set | Pro set + org/memory at Team+ | full + prediction/threat |

**Code alignment note:** `tier_gate.py` today sets adaptive composition at Business+ only. **Target (this spec):** Pro and above use adaptive composition; reconcile in product wiring.

---

## 10. Customer segment policy (layout only — never billing)

**Two axes stay separate:**

| Axis | Controls | Must NOT control |
|------|----------|------------------|
| **Billing tier** | AI quota, Venruk AI, Execution, Publishing, repo count, PR auto-apply, mode/widget limits | Whether solo dev *may* use Org Learning on their repos |
| **Customer segment** | Sidebar workspaces, org sub-nav, default landing, empty-state copy | Scan, learn, or pay |

Implemented in `customer-segment.ts` / `useCustomerSegment()` (K-08).

| Segment | Typical tier | Sidebar workspaces | Organization sub-nav | Default landing |
|---------|--------------|-------------------|----------------------|-----------------|
| **Solo** | Free / Pro | 5 (no Organization) | — | `/engineering` |
| **Small team** | Pro | 6 | Projects, People | `/organization/projects` |
| **Medium** | Pro / Team | 6 | Portfolio, Projects, People, Reports | `/organization` |
| **Organization** | Team / Enterprise | 6 | Full + fleet depth | `/organization` |

**Segment detection (signals, not billing alone):**

```
solo         → 1 repo AND no org tenant
small_team   → 2–10 repos OR org < 10 members
medium       → 11–50 repos OR multiple teams
organization → org tenant + fleet enabled + RBAC scopes
```

Profile chip displays both: e.g. **`Pro · Solo`** or **`Trial · Small team`**.

---

## 11. Org Learning entitlement (PC-08)

Org Learning is **on for every tier**; depth scales by **segment and repo scope**, not a trial teaser.

| Tier / segment | Org Learning scope |
|----------------|-------------------|
| Free · solo | Personal/repo learning from own scans; `venruk learn` CLI |
| Pro · solo / small team | Cross-repo learning within account repo limit |
| Team segment | Org-wide snapshots, projects/people correlation |
| Enterprise | Fleet rollup, compliance-linked learning exports |

Organization **workspace nav** still follows segment (solo hides tab). Learning **data and CLI** remain available — do not block `venruk learn` on Free.

Execution outcomes feed Org Learning automatically (PC-06 → PC-08); gate Execution on tier, not the learning sink.

---

## 12. CLI parity matrix

Dashboard entitlements must match CLI behavior (same manifest when wired).

| Command / surface | Free | Trial | Pro | Enterprise |
|-------------------|------|-------|-----|------------|
| `venruk scan` (all profiles) | ✅ | ✅ | ✅ | ✅ |
| `venruk fix` (show patch) | ✅ | ✅ | ✅ | ✅ |
| `venruk fix --create-pr` | ❌ | ✅ | ✅ | ✅ |
| `venruk execute` / `--auto` | ❌ | ✅ | ✅ | ✅ |
| Venruk AI (`venruk ask`, dashboard panel) | 150/mo | Unlimited | 1,000/mo | Fair-use |
| `venruk learn` / `venruk organization` | ✅ repo | ✅ | ✅ | ✅ + fleet |
| `venruk publish` / export | ❌ | ✅ | ✅ | ✅ + due-diligence |
| `venruk watch` | 1 repo | Unlimited | Unlimited | + SSE |
| GitHub App install | ✅ | ✅ | ✅ | ✅ |

CLI exit messages and dashboard ghost states must use the same copy and upgrade CTA.

---

## 13. Pricing page, registration, and post-login flow

```
venruk.com/pricing  →  Register (email + GitHub OAuth, no card)
                   →  Auto 21-day Trial (full Pro)
                   →  Dashboard landing by segment (solo → /engineering)
                   →  Day 21: soft downgrade to Free OR Upgrade to Pro (card here only)
```

### Pricing page rows (launch)

| | **Free** | **Trial** | **Pro** | **Enterprise** |
|---|----------|-----------|---------|----------------|
| Price | $0 forever | Included 21 days | **$19/mo** annual · **$25/mo** monthly · Founding **$12** | Contact us |
| CTA | Start free | Auto on signup | Upgrade | Form |
| Hero | Scan anything. Fix manually. Share roasts. | Everything unlocked — no card | Venruk AI + Execution + Publishing | SSO · Fleet · Compliance |

**Team:** gray row, "Coming soon — notify me" (demand capture only).

### Above-the-fold differentiators (vs index-only review tools)

Lead the page with **time to value**, not feature laundry lists:

1. **GitHub App** — install → first PR scan in minutes; no multi-day codebase indexing gate.
2. **Full loop** — find (scan) → explain (Venruk AI) → fix (agent) → ship (execution + PR) → learn (PC-08) → publish (PC-07). Greptile-class tools stop at review; Venruk runs the loop.
3. **CLI + Dashboard** — same account, same tier, local or CI.
4. **Honest Free** — real scans and manual fixes forever; upgrade for automation.
5. **Flat seat pricing** — no per-review surprise bills at launch.

Registration may ask optional "team size" for **segment hint only** — never for billing.

---

## 14. Founding Dev mechanics

- **Eligibility:** first **500 paid Pro conversions** (not signups — avoids badge farming).
- **Price lock:** **$12/dev/month for life** on that seat; list price may rise to $29–35 later without punishing early adopters.
- **Badge:** visible on DDE shared exports and profile chip — free marketing.
- **Referral unlock:** invite 2 teammates → +7 trial days **or** permanent +1 repo on Free (in-product; no cash discount).
- **Community:** public Discord from day one; Team/Enterprise demand signals come from there, not surveys.

---

## 15. Ghost state UX (Option C sidebar + trial downgrade)

When Trial → Free, **do not hide** routes the user already used. Option C two-column sidebar behavior:

### Col1 (workspace rail) — segment-driven

Solo: Home · Engineering · Execution · Knowledge · Settings. Organization appears when segment graduates.

### Col2 (context items) — tier + trial history

| Item | Free (post-trial) | Trial / Pro | Locked UX |
|------|-------------------|-------------|-----------|
| Engineering modes | Allowed set (§9) | Expanded set | — |
| PR Review | ✅ | ✅ | — |
| Execution → queue | 🔒 ghost if used in trial | ✅ | Click → upgrade panel with usage dates |
| Knowledge → library | 🔒 ghost if published in trial | ✅ | Same |
| Organization subviews | Segment only | Segment only | Portfolio blocked on small_team (segment) |
| Settings → Billing | ✅ | ✅ | Tier + Founding Dev badge |

**Copy pattern:** `🔒 Venruk AI — available in Pro. You used this Nov 3–24.`

**Never ghost:** scan history readability, DDE, repo-scoped Org Learning, GitHub App settings.

---

## 16. Product wiring backlog (doc → code)

| Item | Status | Location |
|------|--------|----------|
| Entitlements manifest (single source) | ✅ | `src/venruk/platform/entitlements_manifest.json` |
| Trial state + account store | ✅ | `src/venruk/platform/account_state.py` |
| BFF `/v1/api/account/entitlements` | ✅ | `account_entitlements_routes.py` |
| `tier_gate.py` Pro adaptive + Free 150 AI | ✅ | Reads manifest |
| Sidebar ghost states (Option C) | ✅ | `sidebar-context-nav.ts`, `Sidebar.tsx` |
| Venruk AI rename (customer-facing dashboard) | ✅ Partial | PR Review; internal API still `copilot` |
| Stripe Checkout + webhooks → tier | ◻ | See `MVP_GA_LAUNCH_CHECKLIST.md` |
| Pricing / register webpage | ◻ | Marketing site |
| Postgres account store | ◻ | Replace file store at GA |

---

## Appendix — Competitive framing (Greptile-class, launch messaging)

Use on pricing page and sales one-pager; avoid trash-talk — contrast **scope and time-to-value**.

| Dimension | Index-first AI review (e.g. Greptile) | Venruk |
|-----------|----------------------------------------|--------|
| Time to first value | Org indexing, review credits | GitHub App → scan in minutes |
| Scope | Review / Q&A on indexed code | Scan + review + fix + execute + learn + publish |
| Pricing model | Per-seat + per-review overage | Flat per-seat at launch |
| CLI / local | Often cloud-only | CLI + Dashboard parity |
| Growth | — | DDE share loop built in |

Venruk is not "5 years ahead" on every axis — it is **ahead on closed-loop engineering intelligence** while matching or undercutting on entry price. Message breadth + speed, not vanity feature counts.
