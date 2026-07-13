"""Capability inventory — names only, no stable IDs (Wave D).

Canonical names and aliasing: see ``docs/architecture/CAPABILITY_TAXONOMY_RFC.md``
and ``venruk.platform.capability_taxonomy.resolve_capability_alias``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CapabilityEntry:
    name: str
    category: str
    module: str
    status: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "module": self.module,
            "status": self.status,
        }


def build_capability_inventory() -> list[CapabilityEntry]:
    """Inventory of platform capabilities — input to Phase 6 ID assignment."""
    return [
        CapabilityEntry("security.sast", "security", "venruk.scanners", "active"),
        CapabilityEntry("security.sbom", "security", "venruk.sbom", "active"),
        CapabilityEntry("security.governance", "security", "venruk.governance", "active"),
        CapabilityEntry("review.github", "workflow", "venruk.workflow.publish.github", "active"),
        CapabilityEntry("review.gitlab", "workflow", "venruk.workflow.publish.gitlab", "active"),
        CapabilityEntry("review.azure", "workflow", "venruk.workflow.publish.azure_devops", "active"),
        CapabilityEntry("review.bitbucket", "workflow", "venruk.workflow.publish.bitbucket", "active"),
        CapabilityEntry("dashboard.fleet", "dashboard", "venruk.workspace.dashboard", "active"),
        CapabilityEntry("dashboard.executive", "dashboard", "venruk.workspace.dashboard", "active"),
        CapabilityEntry("dashboard.trends", "dashboard", "venruk.workspace.analytics", "active"),
        CapabilityEntry("learning.trends", "learning", "venruk.learning", "active"),
        CapabilityEntry("copilot.review", "copilot", "venruk.copilot", "active"),
        CapabilityEntry("search.workspace", "search", "venruk.search", "active"),
        CapabilityEntry("search.sourcegraph", "search", "venruk.integrations.sourcegraph", "active"),
        CapabilityEntry("runtime.datadog", "runtime", "venruk.integrations.runtime", "active"),
        CapabilityEntry("runtime.sentry", "runtime", "venruk.integrations.runtime", "active"),
        CapabilityEntry("runtime.deployment", "runtime", "venruk.integrations.runtime", "active"),
        CapabilityEntry("ide.vscode", "ide", "packages/venruk-vscode", "active"),
        CapabilityEntry("ide.jetbrains", "ide", "venruk.integrations.jetbrains", "active"),
        CapabilityEntry("devtools.explain", "devtools", "venruk.devtools", "active"),
        CapabilityEntry("analytics.dora", "analytics", "venruk.analytics", "active"),
    ]


def inventory_as_dict() -> dict[str, Any]:
    entries = build_capability_inventory()
    return {
        "inventory_version": "capability-inventory/1.0",
        "count": len(entries),
        "capabilities": [e.to_dict() for e in entries],
    }
