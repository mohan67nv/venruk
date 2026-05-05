# Phase 5 Validation Plan

**Blueprint:** [PHASE5_ARCH_BLUEPRINT.md](../architecture/03-integration/phase5/PHASE5_ARCH_BLUEPRINT.md)  
**Budgets:** [PHASE5_PERFORMANCE_BUDGETS.md](../architecture/03-integration/phase5/PHASE5_PERFORMANCE_BUDGETS.md)  
**Harness:** [tests/benchmarks/phase5/README.md](../../tests/benchmarks/phase5/README.md)

---

## Purpose

Define measurable validation across repository classes **before** Phase 5 feature epics claim parity.

---

## Repository classes

| Class | Description | Fixture | Files (approx) | Languages |
|---|---|---|---:|---|
| **S — Small** | Single service, starter | `tests/benchmarks/phase5/fixtures/small/` | ≤50 | Python |
| **M — Medium** | Multi-module app | `tests/benchmarks/phase5/fixtures/medium/` | ~500 | Python + JS |
| **L — Large** | Service mesh sample | External clone (cached CI) | ~5,000 | Polyglot |
| **E — Enterprise** | Production monorepo | Venruk self-scan + anonymized customer pilot | ~50,000+ | Polyglot |
| **MONO — Monorepo** | Bazel/npm workspaces | External reference (e.g. sample monorepo) | ~200,000 | Polyglot |

---

## Validation matrix

| Epic | S | M | L | E | MONO |
|---|---|---|---|---|---|
| P5-E1 SAST/SBOM | ✅ required | ✅ required | ✅ required | ⚠️ pilot | ⚠️ P5-10 |
| P5-E2 Search/UI | ✅ | ✅ | ⚠️ | ⚠️ | ❌ deferred |
| P5-E3 AI review | ✅ | ✅ | ✅ | ⚠️ | ⚠️ |
| P5-E4 Runtime | ✅ mock | ✅ mock | ⚠️ pilot | ✅ pilot | ❌ |
| P5-E5 GitHub App | ✅ demo repo | ✅ | ✅ | ✅ | ⚠️ |
| P5-E6 Dashboard | ✅ | ✅ | ✅ | ✅ | ⚠️ |
| P5-E7 IDE/MCP | ✅ | ✅ | ⚠️ | ⚠️ | ❌ |

---

## Success criteria per class

### Small (S)
- Quick scan ≤30s
- Full scan ≤2 min
- All P5-E1 rules execute without error
- Store persist + load roundtrip
- Harness CI: **always on**

### Medium (M)
- Full scan ≤5 min (Team+ budget)
- SBOM export valid CycloneDX
- GitHub Check Run demo ≤6 min
- Harness CI: **always on**

### Large (L)
- Full scan ≤15 min
- Incremental scan ≤50% full budget
- Memory ≤4 GB soft limit
- Harness CI: **nightly**

### Enterprise (E)
- Self-scan `venruk scan .` on Venruk repo
- Fleet view 50 repos simulated
- DORA export valid
- Manual quarterly review

### Monorepo (MONO)
- Full scan ≤30 min (Enterprise budget)
- Incremental ≤15 min
- Memory hard cap 8 GB enforced
- Validation: **P5-10 gate**

---

## CI integration

| Job | Trigger | Repos |
|---|---|---|
| `phase5-sla-small` | Every PR | S |
| `phase5-sla-medium` | Every PR | M |
| `phase5-sla-large` | Nightly | L |
| `phase5-validation-e2e` | Weekly | S + M + demo GitHub repo |

---

## Failure policy

1. Budget exceeded → open perf issue with harness output
2. Functional failure → block epic exit criteria
3. Enterprise/Monorepo failures → may defer with ADR waiver (Principal Architect)

---

## Fixture maintenance

- Small/medium fixtures are **synthetic** — committed to repo
- Large/monorepo use pinned external SHAs — documented in harness README
- Fixtures must not contain real secrets or PII
