"""SessionManager — blueprint session facade."""
from __future__ import annotations

from venruk.copilot.conversation.manager import ConversationManager

SessionManager = ConversationManager

__all__ = ["SessionManager", "ConversationManager"]
