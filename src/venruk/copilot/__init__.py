"""Generation 4 — AI Engineering Copilot (GA-10 v2.0 frozen implementation)."""
from venruk.copilot.config import CopilotConfig
from venruk.copilot.conversation.engine import ConversationEngine
from venruk.copilot.conversation.manager import ConversationManager
from venruk.copilot.conversation.policy import ConversationPolicy
from venruk.copilot.compose.composer import ResponseComposer
from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.context.builder import ContextBuilder
from venruk.copilot.execution.record import CopilotExecution
from venruk.copilot.execution.recorder import ExecutionRecorder
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.planner.planner import CopilotPlanner
from venruk.copilot.prompt.assembler import PromptAssembler
from venruk.copilot.providers.mock import MockProvider
from venruk.copilot.providers.router import ModelRouter
from venruk.copilot.capabilities.registry import CapabilityRegistry
from venruk.copilot.skills.registry import SkillRegistry
from venruk.copilot.session.snapshot import ConversationSnapshot

__all__ = [
    "CopilotConfig",
    "CopilotKernel",
    "CopilotResponse",
    "CopilotExecution",
    "ConversationEngine",
    "ConversationManager",
    "ConversationPolicy",
    "ConversationSnapshot",
    "ContextBuilder",
    "CopilotPlanner",
    "PromptAssembler",
    "ResponseComposer",
    "ModelRouter",
    "MockProvider",
    "CapabilityRegistry",
    "SkillRegistry",
    "ExecutionRecorder",
]
