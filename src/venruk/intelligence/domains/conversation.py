"""ENG-0110 — Conversation Intelligence facade."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class ConversationIntelligenceView:
    conversation_context: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"conversation_context": self.conversation_context}


def derive_conversation_intelligence(workspace: EngineeringWorkspace, **_: Any) -> ConversationIntelligenceView:
    return ConversationIntelligenceView(
        conversation_context={
            "repo_id": workspace.repo_id,
            "health_status": workspace.health.status,
            "mcp_ready": True,
            "module": "venruk.intelligence.conversation",
        },
    )
