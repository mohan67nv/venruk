"""Conversation governance — all Part 8 policy domains."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import Enum

from venruk.copilot.conversation.memory import SessionMemory
from venruk.copilot.conversation.models import ConversationSession
from venruk.copilot.execution.record import CopilotExecution
from venruk.copilot.prompt.compression import compress_history
from venruk.copilot.security.prompt_guard import PromptInjectionGuard


class PolicyVerdict(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    REQUIRE_APPROVAL = "require_approval"


@dataclass
class ConversationPolicyConfig:
    max_messages: int = 200
    max_tokens: int = 32000
    max_session_age_hours: int = 72
    block_sensitive_repos: bool = True
    sensitive_repo_patterns: tuple[str, ...] = (".classified", "secret-")
    require_approval_org_queries: bool = False
    audit_retention_days: int = 365
    legal_hold: bool = False
    gdpr_redact_patterns: tuple[str, ...] = (
        r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
        r"\b\d{3}-\d{2}-\d{4}\b",
    )


class ConversationPolicy:
    def __init__(self, config: ConversationPolicyConfig | None = None) -> None:
        self._config = config or ConversationPolicyConfig()
        self._memory: dict[str, SessionMemory] = {}
        self._purged_sessions: set[str] = set()
        self._injection_guard = PromptInjectionGuard()

    def pre_check(self, session: ConversationSession, query: str) -> PolicyVerdict:
        guard = self._injection_guard.check(query)
        if not guard.allowed:
            return PolicyVerdict.BLOCK
        if session.session_id in self._purged_sessions:
            return PolicyVerdict.BLOCK
        if self._config.legal_hold and "purge" in query.lower():
            return PolicyVerdict.BLOCK
        if len(session.history.messages) >= self._config.max_messages:
            return PolicyVerdict.BLOCK
        age = datetime.now(UTC) - session.created_at
        if age > timedelta(hours=self._config.max_session_age_hours):
            return PolicyVerdict.BLOCK
        root = session.context.project_root.lower()
        if self._config.block_sensitive_repos:
            for pat in self._config.sensitive_repo_patterns:
                if pat in root:
                    return PolicyVerdict.BLOCK
        if self._config.require_approval_org_queries and query.lower().startswith("org:"):
            return PolicyVerdict.REQUIRE_APPROVAL
        return PolicyVerdict.ALLOW

    def redact_pii(self, text: str) -> str:
        redacted = text
        for pattern in self._config.gdpr_redact_patterns:
            redacted = re.sub(pattern, "[REDACTED]", redacted)
        return redacted

    def post_check(self, session: ConversationSession, execution: CopilotExecution | None = None) -> None:
        session.updated_at = datetime.now(UTC)
        mem = self._memory.setdefault(session.session_id, SessionMemory())
        if execution is not None:
            mem.set("last_execution_id", execution.execution_id)
            mem.token_estimate += execution.token_usage.total
        if mem.token_estimate > self._config.max_tokens:
            msgs = session.history.messages
            if len(msgs) > 4:
                compressed = compress_history([m.content for m in msgs[:-2]])
                mem.set("compressed_history", compressed)

    def gdpr_purge_session(self, session_id: str) -> None:
        if self._config.legal_hold:
            raise PermissionError("Legal hold active — cannot purge session")
        self._purged_sessions.add(session_id)
        self._memory.pop(session_id, None)

    def session_memory(self, session_id: str) -> SessionMemory:
        return self._memory.setdefault(session_id, SessionMemory())
