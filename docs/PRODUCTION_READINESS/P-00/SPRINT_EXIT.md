# Sprint P-00 Exit Record

**Sprint:** P-00 — Repository Alignment  
**Status:** **COMPLETE**  
**Exit date:** 2026-07-14  
**Next sprint:** P-01 — Design System Foundation

---

## Exit criteria

| Criterion | Result |
|-----------|--------|
| `make test-gate` green | ✅ 1555 passed |
| `pytest tests/` green | ✅ All passed (2 xfail expected) |
| `make check` (PR gate) green | ✅ |
| Release gate definition published | ✅ `RELEASE_GATE_DEFINITION.md` |
| Capability audit complete | ✅ `CAPABILITY_AUDIT.md` |
| GA packaging policy drafted | ✅ `GA_PACKAGING_POLICY.md` |
| Nightly `check-full` workflow | ✅ `venruk-check-full-nightly.yml` |
| Gate expansion ≥20 paths | ✅ +6 entries; product + CLI suites |
| Zero silent test exclusions | ✅ `EXCLUDED_TESTS.md` updated |
| VPAS unchanged | ✅ |
| G-01 CI test truth | ✅ Full suite green |
| G-02 CLI disclosure | ⚠️ Runtime `DeploymentProfile` gating complete; progressive `--help` disclosure → P-09 |
| G-09 lint debt | 📋 Burn-down plan in release gate; full lint → P-06 |
| G-10 packaging | 📋 Policy drafted; classifier change → P-10 |

---

## Key fixes

1. **`docs/enterprise/sales` symlink** → `archive/enterprise/sales` (restored RFP scorecard path after doc archive)
2. **Product test isolation** — L5 wisdom `monkeypatch`; feature-flag defaults aligned
3. **Makefile** — all targets use `uv run` (pytest, ruff, mypy, lint-imports)

---

## Gaps closed

| Gap | Status |
|-----|--------|
| G-01 | ✅ Test truth restored |
| G-02 | ⚠️ Partial (runtime gating done; help UX deferred) |
| G-09 | 📋 Plan only |
| G-10 | 📋 Policy only |

---

## Handoff to P-01

- Design system work unblocked
- CI baseline trustworthy for frontend builds
- No P0 test blockers remain

---

END
