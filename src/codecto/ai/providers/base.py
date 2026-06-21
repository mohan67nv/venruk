"""
Base Provider protocol for AI models.
"""

from typing import Protocol


class BaseProvider(Protocol):
    """
    Interface for AI providers (Ollama, OpenAI, Anthropic, etc.).
    """

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """
        Generate a text response for the given prompt.
        """
        ...

    def chat(self, messages: list[dict[str, str]]) -> str:
        """
        Send a list of chat messages and receive a response.
        Messages format: [{"role": "user", "content": "..."}]
        """
        ...
