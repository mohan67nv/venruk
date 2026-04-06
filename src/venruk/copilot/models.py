"""Generation 4 shared models and enums."""
from __future__ import annotations

from enum import Enum


class OutputFormat(str, Enum):
    MARKDOWN = "markdown"
    JSON = "json"
    IDE_OBJECT = "ide_object"
    CLI = "cli"
    PR_COMMENT = "pr_comment"
    DASHBOARD = "dashboard"
    EXEC_SUMMARY = "exec_summary"


class ConversationState(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class CapabilityLifecycle(str, Enum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    DISABLED = "disabled"


class SkillLifecycle(str, Enum):
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    DISABLED = "disabled"


NO_EVIDENCE_MESSAGE = (
    "I don't have evidence for this in the accumulated intelligence."
)

COPILOT_ENGINE_NAME = "gen4-copilot"
COPILOT_ENGINE_VERSION = "2.0.0"
