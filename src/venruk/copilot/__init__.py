"""Generation 4 — AI Engineering Copilot (GA-10A foundation)."""
from venruk.copilot.kernel import CopilotConfig, CopilotKernel
from venruk.copilot.context.builder import ContextBuilder
from venruk.copilot.prompt.assembler import PromptAssembler
from venruk.copilot.providers.mock import MockProvider

__all__ = [
    "CopilotConfig",
    "CopilotKernel",
    "ContextBuilder",
    "PromptAssembler",
    "MockProvider",
]
