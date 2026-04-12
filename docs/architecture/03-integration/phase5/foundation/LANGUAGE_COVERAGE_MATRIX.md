# Language Coverage Matrix — Phase 5

**Status:** Living document (baseline Sprint P5-1)  
**Epic:** P5-E1  
**RFC:** [RULE_PACK_EXPANSION_RFC.md](RULE_PACK_EXPANSION_RFC.md)

**Legend:** ✅ Full | ⚠️ Partial | ❌ None | 🎯 P5 target

---

## Primary languages

| Language | SAST | Secrets | Dependencies | IaC/K8s | Quality | Phase 5 target |
|---|---|---|---|---|---|---|
| Python | ⚠️ → ✅ | ✅ | ✅ | — | ✅ | 🎯 Full |
| JavaScript/TypeScript | ⚠️ → ✅ | ✅ | ✅ | — | ⚠️ | 🎯 Full |
| Java | ❌ → ⚠️ | ✅ | ✅ | — | ⚠️ | 🎯 Partial+ |
| Go | ❌ → ⚠️ | ✅ | ✅ | — | ⚠️ | 🎯 Partial+ |
| C# | ❌ → ⚠️ | ⚠️ | ✅ | — | ❌ | 🎯 Partial |
| Ruby | ❌ → ⚠️ | ⚠️ | ✅ | — | ❌ | 🎯 Partial |
| PHP | ❌ → ⚠️ | ⚠️ | ✅ | — | ❌ | 🎯 Partial |
| Rust | ❌ | ⚠️ | ✅ | — | ❌ | 🎯 Partial |
| Kotlin | ❌ | ⚠️ | ✅ | — | ❌ | 🎯 Partial |
| Swift | ❌ | ❌ | ⚠️ | — | ❌ | 🎯 Partial |

---

## Infrastructure languages

| Language | Scanner | Coverage | P5 target |
|---|---|---|---|
| Terraform/HCL | `terraform` plugin | ⚠️ | 🎯 Full |
| Kubernetes YAML | `kubernetes` plugin | ⚠️ | 🎯 Full |
| Dockerfiles | `docker` plugin | ⚠️ | 🎯 Full |
| Helm | — | ❌ | 🎯 Partial (via K8s) |
| CloudFormation | — | ❌ | V1.1 |

---

## Coverage score

| Metric | Today | P5-E1 exit (P5-3) | P5-E10 exit |
|---|---:|---:|---:|
| Primary langs at Partial+ | 3/10 → **8/10** | **8/10** | 10/10 |
| Infra langs at Partial+ | 2/4 → **3/4** | **4/4** | 4/4 |
| **Matrix score** | **35% → 80%** | **80%** | **95%** |

---

## Scanner registry mapping

See [SCANNER_REGISTRY_EXPANSION_PLAN.md](SCANNER_REGISTRY_EXPANSION_PLAN.md).

---

## Validation

Each language row must have:

1. ≥1 fixture repo in [PHASE5_VALIDATION_PLAN.md](../../../../validation/PHASE5_VALIDATION_PLAN.md)
2. ≥1 rule regression test in `tests/unit/scanners/sast/`
3. SLA harness entry if primary language
