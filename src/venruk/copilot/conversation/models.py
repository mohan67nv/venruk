"""Conversation models (GA-10 v2.0)."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from venruk.copilot.models import ConversationState


@dataclass
class Message:
    message_id: str
    role: str
    content: str
    citations: tuple[str, ...] = ()
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationHistory:
    messages: list[Message] = field(default_factory=list)

    def append(self, message: Message) -> None:
        self.messages.append(message)

    def tail(self, n: int = 10) -> list[Message]:
        return self.messages[-n:]


@dataclass
class ConversationContext:
    organization_id: str = "default"
    tenant_id: str = "default"
    project_root: str = "."
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationSession:
    session_id: str
    organization_id: str
    tenant_id: str = "default"
    state: ConversationState = ConversationState.ACTIVE
    history: ConversationHistory = field(default_factory=ConversationHistory)
    context: ConversationContext = field(default_factory=ConversationContext)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass
class Conversation:
    session: ConversationSession

    @property
    def session_id(self) -> str:
        return self.session.session_id
