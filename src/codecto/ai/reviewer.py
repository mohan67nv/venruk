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

    def review_pr(self, findings: list[Finding]) -> str:
        """
        Generates a comprehensive Code Review summary for a Pull Request based on scan findings.
        """
        if not findings:
            return "No vulnerabilities found! The PR looks great. Ship it! 🚀"

        prompt = (
            "You are CodeCTO, an elite Security Architect performing a code review on a Pull Request. "
            "I will provide a list of vulnerabilities detected by the static analysis engine. "
            "Please generate a comprehensive, human-readable Code Review summary. "
            "Do NOT just list the findings. Instead, synthesize them into a coherent review. "
            "Group them logically (e.g., Security, Architecture, Quality). "
            "Suggest concrete refactoring or architectural improvements (e.g., 'Extract this logic', 'Use parameterized queries here').\n\n"
            "Here are the findings:\n"
        )

        for i, f in enumerate(findings, 1):
            file_info = f.location.file_path if f.location else "Unknown file"
            prompt += f"{i}. [{f.severity.name}] {f.title} in {file_info}: {f.description}\n"

        prompt += "\nFormat your response in Markdown, suitable for a GitHub PR comment."
        return self.provider.generate(prompt=prompt, system_prompt=self.system_prompt)

    def analyze_compliance(self, findings: list[Finding]) -> str:
        """
        Maps technical vulnerabilities to regulatory compliance frameworks (SOC2, GDPR).
        """
        prompt = (
            "You are CodeCTO, a seasoned Compliance Auditor and Security Engineer. "
            "I have scanned a codebase and found the following vulnerabilities. "
            "Please map these technical findings to common compliance framework controls, specifically focusing on SOC2 and GDPR. "
            "Perform a Gap Analysis: explain which compliance controls are failing due to these findings, and what the business risk is.\n\n"
            "Here are the findings:\n"
        )
        for i, f in enumerate(findings, 1):
            file_info = f.location.file_path if f.location else "Unknown file"
            prompt += f"{i}. [{f.severity.name}] {f.title} in {file_info}: {f.description}\n"

        prompt += "\nFormat your response as a professional Audit Report in Markdown."
        return self.provider.generate(prompt=prompt, system_prompt=self.system_prompt)
