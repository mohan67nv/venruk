# LLM governance — ES10 / MRP-11

**Implementation:** `venruk.copilot.conversation.policy.ConversationPolicy`

## Policy domains

| Control | Default | Enterprise override |
|---|---|---|
| Max messages per session | 200 | Configurable |
| Max tokens (estimate) | 32,000 | Cost cap per tenant |
| Session max age | 72 hours | Shorter for regulated tenants |
| PII redaction | Email, SSN patterns | Extend via `gdpr_redact_patterns` |
| Sensitive repo block | `.classified`, `secret-` paths | Custom patterns |
| Audit retention | 365 days | Legal hold blocks purge |
| Org-wide queries | Optional approval | `require_approval_org_queries` |

## Defaults for buyers

- **Local model default** (Ollama) — code stays on customer network
- **BYOK optional** — OpenAI/Anthropic keys via `AIConfig`, never logged
- **No training on customer code** — session memory purged via `gdpr_purge_session`

## Security FAQ (“where does code go?”)

1. Scan artifacts remain in customer store (filesystem or Postgres RLS).
2. Copilot prompts include finding context only when explicitly invoked.
3. PII is redacted before audit log persistence.
4. Air-gapped path: see [air-gapped.md](air-gapped.md).
