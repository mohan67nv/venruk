"""Ecosystem marketplace registry (Phase 6 Layer 6)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class IntegrationPlugin:
    plugin_id: str
    name: str
    category: str
    certified: bool = False


MARKETPLACE_PLUGINS: tuple[IntegrationPlugin, ...] = (
    IntegrationPlugin("backstage", "Backstage Capabilities", "portal", certified=True),
    IntegrationPlugin("github-checks", "GitHub Checks", "ci", certified=True),
    IntegrationPlugin("jira", "Jira Outcomes", "workflow", certified=False),
    IntegrationPlugin("datadog", "Datadog Runtime Bridge", "observability", certified=False),
    IntegrationPlugin("slack", "Slack Notifications", "messaging", certified=False),
)
