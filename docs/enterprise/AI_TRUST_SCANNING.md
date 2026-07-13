# AI Trust Scanning — Native Engine NE-4

**Venruk is the first engineering intelligence platform with deterministic `CC-AI-*` SAST rules** for agent and LLM trust boundaries — not probabilistic review alone.

---

## What we scan (deterministic)

| Rule family | Coverage |
|---|---|
| `CC-AI-001…003` | Agent/LLM output → subprocess, eval, SQL |
| `CC-AI-004…005` | Tool auto-approval, MCP registration without approval gate |
| `CC-AI-006` | Fail-open exception handlers around tool execution |
| `CC-AI-007` | Ungrounded LLM output rendering |
| `CC-AI-008…010` | Prompt injection patterns in application code |

---

## Runtime bridge

Scan findings map to `copilot/security/prompt_guard.py` expectations via `copilot/security/scan_bridge.py`:

- **Scan time:** CC-AI rules flag vulnerable patterns in source
- **Runtime:** PromptInjectionGuard blocks instruction override and exfiltration attempts
- **Evidence:** Every CRITICAL CC-AI finding carries `ai_trust_surface` metadata for GA-3A ranking

---

## Benchmark

- **Corpus:** 16 vulnerable + 1 FP panel (`agent_vulnerable/`)
- **Recall gate:** ≥85% (NE-G19)
- **Evidence:** `native_engine/evidence/ne-4-ai-trust-benchmark.json`

---

## Positioning vs competitors

| Capability | CodeRabbit / Greptile | Venruk NE-4 |
|---|---|---|
| AI review (LLM) | ✅ | ✅ (Gen4 copilot) |
| Deterministic AI-trust SAST | ❌ | ⭐ **CC-AI-*** |
| Runtime prompt guard | ❌ | ✅ P6-11 |
| Scan → runtime bridge | ❌ | ✅ scan_bridge |

*Deterministic rules where we lead; LLM review where it augments.*
