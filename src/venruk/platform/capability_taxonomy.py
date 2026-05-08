"""Capability taxonomy resolver (MRP-04 / AS3)."""

from __future__ import annotations

from enum import Enum

# Aliasing table: alternate names → canonical inventory name (no renames).
_CAPABILITY_ALIASES: dict[str, str] = {
    "copilot_capability_key.review_pr": "copilot.review",
    "platform_capability_id.security_sast": "security.sast",
    "capability_pack_id.enterprise_security": "security.governance",
    "capability_inventory_name.sast": "security.sast",
    "gen4.explain_finding": "devtools.explain",
    "gen4.impact_analysis": "devtools.explain",
    "mcp.venruk_explain": "devtools.explain",
    "mcp.venruk_policy_evaluate": "security.governance",
}


class CapabilityNamespace(str, Enum):
    """RFC §3 namespaces — public capability ID families."""

    COPILOT = "copilot_capability_key"
    INVENTORY = "capability_inventory_name"
    PLATFORM = "platform_capability_id"
    PACK = "capability_pack_id"
    MCP = "mcp"


def resolve_capability_alias(name: str) -> str:
    """
    Resolve an alias or namespaced key to the canonical inventory name.

    Accepts bare inventory names (``security.sast``) or aliased keys.
    """
    normalized = name.strip()
    if normalized in _CAPABILITY_ALIASES:
        return _CAPABILITY_ALIASES[normalized]
    for prefix in CapabilityNamespace:
        prefix_dot = f"{prefix.value}."
        if normalized.startswith(prefix_dot):
            suffix = normalized[len(prefix_dot) :]
            candidate = _CAPABILITY_ALIASES.get(normalized, suffix.replace("_", "."))
            return candidate
    return normalized
