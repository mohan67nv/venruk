from typing import Optional
from codecto.core.models import Finding
from codecto.ai.providers.base import BaseProvider


class AIReviewer:
    """
    AI Security Reviewer that analyzes findings and suggests fixes.
    """

    def __init__(self, provider: BaseProvider):
        self.provider = provider
        self.system_prompt = (
            "You are CodeCTO, a senior application security engineer and code reviewer. "
            "You provide clear, concise explanations of security vulnerabilities and "
            "code quality issues, followed by exact code patches to fix them. "
            "Always format code patches using markdown code blocks."
        )

    def explain_finding(self, finding: Finding) -> str:
        """
        Generates an explanation and fix suggestion for a specific finding.
        """
        prompt = (
            f"I have a code finding from the '{finding.scanner}' scanner.\n"
            f"Title: {finding.title}\n"
            f"Description: {finding.description}\n"
            f"Severity: {finding.severity.name}\n"
        )

        if finding.location:
            prompt += f"File: {finding.location.file_path}\n"
            if finding.location.start_line:
                prompt += f"Lines: {finding.location.start_line}-{finding.location.end_line}\n"
            if finding.location.snippet:
                prompt += f"Code Snippet:\n```\n{finding.location.snippet}\n```\n"

        prompt += "\nPlease explain why this is an issue and how to fix it with a code example."

        return self.provider.generate(prompt=prompt, system_prompt=self.system_prompt)
