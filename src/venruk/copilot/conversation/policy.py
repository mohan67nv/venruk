"""Conversation governance (GA-10 v2.0)."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from venruk.copilot.conversation.models import ConversationSession


class PolicyVerdict(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    REQUIRE_APPROVAL = "require_approval"


@dataclass(frozen=True)
class ConversationPolicyConfig:
    max_messages: int = 200
    max_session_age_hours: int = 72
    block_sensitive_repos: bool = True
    sensitive_repo_patterns: tuple[str, ...] = (".classified", "secret-")


class ConversationPolicy:
    """Pre/post governance for conversations."""

    def __init__(self, config: ConversationPolicyConfig | None = None) -> None:
        self._config = config or ConversationPolicyConfig()

    def pre_check(self, session: ConversationSession, query: str) -> PolicyVerdict:
        if len(session.history.messages) >= self._config.max_messages:
            return PolicyVerdict.BLOCK
        root = session.context.project_root.lower()
        if self._config.block_sensitive_repos:
            for pat in self._config.sensitive_repo_patterns:
                if pat in root:
                    return PolicyVerdict.BLOCK
        return PolicyVerdict.ALLOW

    def post_check(self, session: ConversationSession) -> None:
        session.updated_at = session.updated_at  # lifecycle hook for retention indexing
