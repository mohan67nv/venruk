"""Generation 4 — AI Engineering Copilot (GA-10 v2.0)."""
from venruk.copilot.config import CopilotConfig, DeploymentProfileHooks
from venruk.copilot.conversation.engine import ConversationEngine
from venruk.copilot.conversation.manager import ConversationManager
from venruk.copilot.conversation.policy import ConversationPolicy
from venruk.copilot.conversation.replay import ConversationReplay
from venruk.copilot.compose.composer import ResponseComposer
from venruk.copilot.compose.formats import StructuredOutputSpec
from venruk.copilot.compose.models import CopilotResponse
from venruk.copilot.context.builder import ContextBuilder
from venruk.copilot.execution.record import CopilotExecution
from venruk.copilot.execution.recorder import ExecutionRecorder
from venruk.copilot.execution.store import ExecutionStore
from venruk.copilot.kernel import CopilotKernel
from venruk.copilot.models import CopilotScope, OutputFormat
from venruk.copilot.planner.planner import CopilotPlanner
from venruk.copilot.prompt.assembler import PromptAssembler
from venruk.copilot.providers.mock import MockProvider
from venruk.copilot.providers.router import ModelRouter
from venruk.copilot.capabilities.registry import CapabilityRegistry
from venruk.copilot.skills.registry import SkillRegistry
from venruk.copilot.session.manager import SessionManager
from venruk.copilot.session.snapshot import ConversationSnapshot
from venruk.copilot.tools.registry import ToolRegistry

__all__ = [
    "CopilotConfig",
    "CopilotKernel",
    "CopilotResponse",
    "CopilotExecution",
    "CopilotScope",
    "ConversationEngine",
    "ConversationManager",
    "ConversationPolicy",
    "ConversationReplay",
    "ConversationSnapshot",
    "ContextBuilder",
    "CopilotPlanner",
    "DeploymentProfileHooks",
    "ExecutionRecorder",
    "ExecutionStore",
    "MockProvider",
    "ModelRouter",
    "OutputFormat",
    "PromptAssembler",
    "ResponseComposer",
    "CapabilityRegistry",
    "SkillRegistry",
    "SessionManager",
    "StructuredOutputSpec",
    "ToolRegistry",
]
