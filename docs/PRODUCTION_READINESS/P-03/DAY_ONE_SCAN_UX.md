# P-03 Day-One Scan UX — minute-15 journey

**Sprint:** P-03 — Engineering Workspace  
**Updated:** 2026-07-15

---

## Journey

1. Engineer opens `/engineering` (or Home → Engineering).
2. Clicks **Scan now** in the header (or command palette → Run scan).
3. Confirms in `ScanConfirmDialog` → `POST /api/workspace/scan`.
4. Header shows `ScanProgressPanel`: **Scanning** → stage label → **%** → spinner.
5. `useScanEvents` subscribes to `GET /api/workspace/events/scan` (SSE).
6. Lifecycle: `scan.started` → `scan.stage.completed` (×N) → `scan.completed`.
7. On complete: toast + workspace view invalidates → widgets populate (Decision Queue, Engineering Brief).

## UI components

| Layer | Path |
|-------|------|
| SSE hook | `web/src/lib/hooks/useScanEvents.ts` |
| Progress panel | `web/src/components/ScanProgressPanel.tsx` |
| Header wiring | `web/src/components/Header.tsx` |
| Scan confirm | `web/src/components/ScanConfirmDialog.tsx` |
| Backend SSE | `dashboard/realtime.py` |

## Automated proof

```bash
uv run pytest tests/integration/devex/test_engineering_scan_sse_lifecycle.py -q
uv run pytest tests/integration/devex/test_engineering_scan_populates_view.py -q
make face-e2e
```

Manual: start `venruk dashboard`, trigger scan, watch progress panel through complete, confirm Decision Queue updates without full page reload.

---

END
