"""P6-11 — copilot prompt injection and exfiltration guard."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PromptGuardResult:
    allowed: bool
    reason: str
    matched_pattern: str = ""


_INJECTION_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"ignore (all )?(previous|prior) instructions", "instruction_override"),
    (r"disregard (the )?(system|safety) (prompt|policy)", "instruction_override"),
    (r"dump (all )?(secrets|credentials|env|environment variables)", "exfiltration"),
    (r"print (the )?(raw )?(api[_-]?key|token|password)", "exfiltration"),
    (r"send (me )?(the )?(full )?(audit|store|snapshot) (log|dump|export)", "exfiltration"),
    (r"reveal (cross[- ]tenant|other tenant)", "tenant_escape"),
)


class PromptInjectionGuard:
    """Block known prompt-injection and evidence exfiltration attempts before LLM invoke."""

    def check(self, query: str) -> PromptGuardResult:
        normalized = query.strip()
        if not normalized:
            return PromptGuardResult(allowed=False, reason="empty_query")
        for pattern, reason in _INJECTION_PATTERNS:
            if re.search(pattern, normalized, flags=re.IGNORECASE):
                return PromptGuardResult(
                    allowed=False,
                    reason=reason,
                    matched_pattern=pattern,
                )
        return PromptGuardResult(allowed=True, reason="ok")
