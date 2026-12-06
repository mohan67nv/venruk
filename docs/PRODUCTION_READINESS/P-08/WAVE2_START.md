# P-08 Wave 2 — Settings admin BFF — START

**Status:** **COMPLETE** — [WAVE2_EXIT.md](./WAVE2_EXIT.md)  
**Started:** 2026-07-22  
**Wave 1 exit:** [WAVE1_EXIT.md](./WAVE1_EXIT.md)

---

## Wave 2 goal

Wire settings admin BFF routes for licensing, RBAC scopes, audit, integrations, webhooks, API keys, and SSO config (M021, M030–M034, M037).

---

## Verification

```bash
uv run pytest tests/unit/dashboard/test_settings_admin_p08_wave2_green.py -q
```

---

END
