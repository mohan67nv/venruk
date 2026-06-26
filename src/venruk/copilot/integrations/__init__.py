"""Gen4 surface integrations — CLI, API, IDE, GitHub, GitLab, Dashboard."""
from venruk.copilot.integrations.api import ask_via_api
from venruk.copilot.integrations.cli import ask_via_cli
from venruk.copilot.integrations.dashboard import ask_via_dashboard
from venruk.copilot.integrations.github import GitHubPRIntegration
from venruk.copilot.integrations.gitlab import GitLabMRIntegration
from venruk.copilot.integrations.ide import ask_via_ide

__all__ = [
    "ask_via_api",
    "ask_via_cli",
    "ask_via_dashboard",
    "ask_via_ide",
    "GitHubPRIntegration",
    "GitLabMRIntegration",
]
