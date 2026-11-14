# Venruk MVP → GA Launch Checklist

Pre-launch operating guide for **minimum viable GA**: product wiring, cloud, payments, legal, and branding. Assumes company registration may land in **India** or **Germany** in a few weeks — you can still prepare and soft-launch before the entity is final.

**Not legal advice.** Confirm tax, entity, and Stripe requirements with a qualified advisor in your chosen jurisdiction.

---

## 0. Can you register Stripe before the company exists?

**Yes, for early MVP — with limits.**

| Situation | What to do |
|-----------|------------|
| **No company yet (now)** | Stripe **individual / sole proprietor** account in the country where *you* tax-resident. Accept payments in your name; migrate to company account later. |
| **India (few weeks)** | Common path: start as **sole proprietorship** or **OPC/Pvt Ltd** when ready. Stripe India supports registered businesses; sole prop possible with PAN + bank. GST registration required once turnover crosses threshold (₹20L+ typically for services — confirm with CA). |
| **Germany (few weeks)** | **Einzelunternehmen** (freelancer) or **GmbH/UG**. GmbH takes longer; Einzelunternehmen + Stripe DE is faster for MVP. USt-IdNr / Kleinunternehmer rules apply — ask Steuerberater. |
| **After company registers** | Create **new Stripe account** for the company *or* contact Stripe support to **transfer** account ownership. Update Terms, Privacy, invoices, and Customer Portal legal name. |

**Recommendation:** Start Stripe setup **now** as individual in your current tax residence if you want to test checkout. Do **not** block product wiring on company formation — block only **live** charges and formal B2B contracts.

---

## 1. Tech stack — cloud & hosting (MVP)

| Layer | MVP choice | GA notes |
|-------|------------|----------|
| **Dashboard (Face)** | FastAPI BFF + Next.js static export (already in repo) | Host on **Vercel** (frontend) + **Fly.io / Railway / AWS ECS** (API) or single VM |
| **CLI** | PyPI package `venruk` | Same semver as cloud API |
| **Auth** | GitHub OAuth (signup) + JWT/session | Add Google later; SSO = Enterprise manual |
| **Database** | File store (`.venruk/store`) for MVP trial state | **Postgres** (Supabase / Neon / RDS) before GA scale |
| **Object storage** | Local / repo-adjacent | **S3 / R2** for scan artifacts, exports |
| **Queue / workers** | In-process / existing worker queue | Redis + worker fleet for scan burst |
| **Domain** | Your domain → marketing + app subdomains | `venruk.com` marketing, `app.venruk.com` dashboard, `api.venruk.com` BFF |
| **GitHub App** | Required for time-to-value story | Register GitHub App early (OAuth + webhooks) |
| **Email** | Resend / Postmark / SES | Trial day-14 nudge, receipts |
| **Analytics** | Plausible / PostHog (EU-friendly for DE) | Trial → Pro funnel, time-to-first-scan |
| **Error tracking** | Sentry | Dashboard + API |
| **Secrets** | `.env` + host secret manager | Doppler / AWS SM / Fly secrets |

**Minimum cloud bill MVP:** ~$50–150/mo (single API VM + Vercel hobby + domain + email).

---

## 2. Tech stack — payments (Stripe)

Already in repo: `src/venruk/platform/billing.py` (meter adapter), entitlements manifest, account trial state.

| Item | MVP action |
|------|------------|
| **Stripe account** | Individual now → company migration when registered |
| **Products** | Pro Monthly $25, Pro Annual $19/seat/mo, Founding Dev $12 (coupon or separate price) |
| **Checkout** | Stripe Checkout Session (hosted — fastest) |
| **Customer Portal** | Billing management, cancel, invoice history |
| **Webhooks** | `checkout.session.completed`, `customer.subscription.updated/deleted`, `invoice.paid` |
| **Env vars** | `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`, `VENRUK_BILLING_PROVIDER=stripe` |
| **Entitlements sync** | Webhook → set `billing_tier=pro` on account record → dashboard reads `/v1/api/account/entitlements` |

**Do not build:** usage-meter billing, Team self-serve, Enterprise Stripe — per tiering spec v3.

**Webhook → tier mapping (implement next):**

```
subscription active + price founding → billing_tier=pro, founding_dev=true
subscription active + price pro      → billing_tier=pro
subscription canceled / unpaid       → billing_tier=free (soft downgrade + ghosts)
```

---

## 3. Legal fulfillment (MVP minimum)

| Document | MVP | India note | Germany note |
|----------|-----|------------|--------------|
| **Terms of Service** | Required before paid checkout | IT Act, consumer rules | BGB, AGB requirements |
| **Privacy Policy** | Required (GDPR either way if EU users) | DPDPA 2023 alignment | GDPR + Impressum |
| **Impressum** | If marketing site targets DE/EU | — | **Legally required** on `.de` / DE audience |
| **Cookie consent** | If analytics/marketing cookies | — | GDPR ePrivacy |
| **DPA** | Template ready; Enterprise only at first | — | Standard for B2B DE |
| **Refund policy** | 14-day or pro-rata — state clearly | Consumer protection | Widerrufsrecht for B2C |
| **Open-source licenses** | NOTICE file for bundled scanners | — | — |
| **GitHub App** | GitHub Marketplace terms + your ToS link | — | — |

**Before first paid dollar:** ToS + Privacy live on domain, linked from checkout and GitHub App settings.

**Company timing:**

- **India Pvt Ltd:** Often 2–4 weeks; use sole prop + Stripe individual until incorporated.
- **Germany GmbH:** 4–8+ weeks; Einzelunternehmen or wait for UG/GmbH before B2B invoices with VAT ID.

---

## 4. Branding & domain (you have a domain)

| Asset | MVP |
|-------|-----|
| **Domain DNS** | Apex → marketing; `app` → dashboard; `api` → BFF |
| **Logo / wordmark** | SVG for dashboard header + DDE exports |
| **Founding Dev badge** | On shared roast/wrapped (tiering §14) |
| **Pricing page** | Free / Trial / Pro / Enterprise contact — lead with GitHub App + time-to-value |
| **Favicon + OG images** | Social share for DDE loop |
| **Support email** | `hello@` or `support@` on domain (Google Workspace / Zoho) |
| **Status page** | Optional: Instatus / Better Stack |

---

## 5. Product wiring status (repo)

| Item | Status | Location |
|------|--------|----------|
| Entitlements manifest (single source) | ✅ Done | `src/venruk/platform/entitlements_manifest.json` (+ web mirror) |
| Trial state + account store | ✅ Done | `src/venruk/platform/account_state.py` |
| BFF entitlements API | ✅ Done | `GET /v1/api/account/entitlements` |
| tier_gate Pro adaptive + Free 150 AI | ✅ Done | `tier_gate.py` ← manifest |
| Sidebar ghost states | ✅ Done | Option C sidebar + entitlements hook |
| Venruk AI customer strings (dashboard) | ✅ Partial | PR Review panel; API paths still `/copilot` internally |
| Stripe Checkout + webhooks | ◻ You + next PR | Wire webhook → `AccountStateStore` |
| Pricing / register webpage | ◻ You | Static site or Next marketing route |
| Postgres account store | ◻ GA | Replace file store |
| GitHub OAuth production | ◻ GA | Replace dev login |

---

## 6. MVP → GA gate checklist

### Phase A — Soft launch (no company required)

- [ ] Domain live with landing + pricing copy
- [ ] GitHub App created (dev/staging)
- [ ] Dashboard deployed (`app.` subdomain)
- [ ] Free signup + 21-day trial (file-backed account store OK)
- [ ] CLI install docs + `venruk scan` happy path
- [ ] Privacy + Terms (generator + lawyer review later)
- [ ] Stripe **test mode** Checkout end-to-end
- [ ] Discord / community link

### Phase B — Paid GA (company + Stripe live)

- [ ] Legal entity registered (IN or DE)
- [ ] Stripe **live** account under company (or migrated)
- [ ] GST / VAT ID on invoices if applicable
- [ ] Webhook → `billing_tier=pro` production tested
- [ ] Founding Dev price + cap (500 converts)
- [ ] Email: trial day 14, receipt, failed payment
- [ ] Impressum (DE) / contact address on site
- [ ] Backup + incident runbook
- [ ] PostHog/Plausible: trial → Pro conversion dashboard

### Phase C — Post-GA (30–90 days)

- [ ] Postgres migration for accounts
- [ ] Team waitlist → build signal review
- [ ] Enterprise contact form → manual provisioning playbook
- [ ] Raise list price path ($29–35) without touching Founding Dev locks

---

## 7. Environment variables (launch bundle)

```bash
# Core
VENRUK_BILLING_PROVIDER=stripe          # jsonl for local-only
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
STRIPE_PRICE_PRO_MONTHLY=price_...
STRIPE_PRICE_PRO_ANNUAL=price_...
STRIPE_PRICE_FOUNDING_DEV=price_...

# Auth (when wired)
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
VENRUK_SESSION_SECRET=

# Account store (MVP file; GA postgres URL)
VENRUK_ACCOUNT_STORE=.venruk/store/accounts

# Optional overrides
VENRUK_BILLING_TIER=free                # dev only
VENRUK_BILLING_EVENTS_PATH=.venruk/store/billing_events.jsonl
```

---

## 8. Decision: India vs Germany (quick tradeoff)

| Factor | India | Germany |
|--------|-------|---------|
| Stripe setup speed | Good for Indian entity; individual PAN path | Einzelunternehmen fast; GmbH slow |
| EU GDPR default | Export + DPA for EU customers | Native if DE entity + EU hosting |
| Dev tool market | Growing; price-sensitive | Strong B2B; compliance buyers |
| Tax complexity | GST, TDS on services | USt, Kleinunternehmer, GmbH accounting cost |

**Pragmatic MVP:** Incorporate where *you* are tax-resident first; sell globally with English pricing page + GDPR-compliant Privacy. Revisit entity if Enterprise pipeline clusters in EU (DE subsidiary) or IN (Pvt Ltd for local enterprise).

---

## 9. Related docs

- Tiering spec v3: `docs/PRODUCTION_READINESS/FRONTEND/venruk_tiering_and_usage_caps.md`
- Billing adapter: `docs/enterprise/BILLING_PRODUCTION_READINESS.md`
- Live execution: `docs/PRODUCTION_READINESS/01_LIVE_EXECUTION_STATUS.md`

---

*Last updated: 2026-07-18 — entitlements + trial wiring landed in product code.*
