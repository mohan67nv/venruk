"""
CapabilityRegistry — capability registration and discovery.

The registry is the permanent catalog of all capabilities that the
RepositoryIntelligenceEngine can execute.  It separates capability
discovery from capability execution.

Design contract
---------------
- Capabilities are registered by capability_id (unique, immutable after registration).
- The registry distinguishes ACTIVE capabilities (registered, runnable) from
  PLANNED capabilities (declared but not yet implemented).
- Duplicate registration raises CapabilityAlreadyRegisteredError.
- Capabilities may be retrieved by ID or listed in registration order.
- The registry is per-instance (not a global singleton) to support testing.

Planned capabilities (GA-5 through GA-N)
-----------------------------------------
These capability IDs are reserved.  When their implementations are ready,
they are registered via CapabilityRegistry.register().  Until then they
appear in PLANNED_CAPABILITIES so consumers know what is coming.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from venruk.intelligence.repository.capability import RepositoryCapability


# ── Planned future capability IDs ─────────────────────────────────────────────
# These are reserved.  Do NOT implement them here.
# Register concrete implementations when GA-5+ epics are delivered.

PLANNED_CAPABILITIES: tuple[str, ...] = (
    "capability.semantic_duplicate_detection",  # GA-5B
    "capability.repository_evolution",          # GA-5C
    "capability.knowledge_reuse",               # GA-5D
    "capability.architecture_discovery",        # GA-5E
    "capability.pattern_discovery",             # GA-5F
    "capability.repository_search",             # GA-5G
    "capability.component_similarity",          # GA-5H
    "capability.dead_code_discovery",           # GA-5I
    "capability.ai_prompt_discovery",           # GA-5J
    "capability.ai_agent_discovery",            # GA-5K
    "capability.compliance_discovery",          # GA-5L
)


class CapabilityAlreadyRegisteredError(Exception):
    """Raised when a capability_id is registered more than once."""
    def __init__(self, capability_id: str) -> None:
        super().__init__(f"Capability '{capability_id}' is already registered")
        self.capability_id = capability_id


class CapabilityNotFoundError(Exception):
    """Raised when a capability_id is not in the registry."""
    def __init__(self, capability_id: str) -> None:
        super().__init__(f"Capability '{capability_id}' is not registered")
        self.capability_id = capability_id


class CapabilityRegistry:
    """
    Registry of RepositoryCapability instances.

    Maintains registration order for deterministic execution.
    Every engine instance gets its own registry.

    Usage
    -----
    ::

        registry = CapabilityRegistry()
        registry.register(SecurityHotspotCapability())
        registry.register(OwnershipGapCapability())

        cap = registry.get("capability.security_hotspot")
        all_caps = registry.all_capabilities()
    """

    def __init__(self) -> None:
        self._capabilities: dict[str, "RepositoryCapability"] = {}
        self._order: list[str] = []

    def register(self, capability: "RepositoryCapability") -> None:
        """
        Register a capability.

        Raises CapabilityAlreadyRegisteredError if the ID is already taken.
        """
        cid = capability.capability_id
        if cid in self._capabilities:
            raise CapabilityAlreadyRegisteredError(cid)
        self._capabilities[cid] = capability
        self._order.append(cid)

    def unregister(self, capability_id: str) -> None:
        """Remove a capability from the registry (useful in tests)."""
        if capability_id not in self._capabilities:
            raise CapabilityNotFoundError(capability_id)
        del self._capabilities[capability_id]
        self._order.remove(capability_id)

    def get(self, capability_id: str) -> "RepositoryCapability":
        """Return the capability with *capability_id*.  Raises if not found."""
        if capability_id not in self._capabilities:
            raise CapabilityNotFoundError(capability_id)
        return self._capabilities[capability_id]

    def has(self, capability_id: str) -> bool:
        """Return True when *capability_id* is registered."""
        return capability_id in self._capabilities

    def all_capabilities(self) -> list["RepositoryCapability"]:
        """Return all registered capabilities in registration order."""
        return [self._capabilities[cid] for cid in self._order]

    def capability_ids(self) -> list[str]:
        """Return all registered capability IDs in registration order."""
        return list(self._order)

    def planned_capability_ids(self) -> tuple[str, ...]:
        """Return the tuple of planned (not yet implemented) capability IDs."""
        return PLANNED_CAPABILITIES

    def __len__(self) -> int:
        return len(self._capabilities)

    def __repr__(self) -> str:
        return f"CapabilityRegistry(registered={self._order}, planned={len(PLANNED_CAPABILITIES)})"


# Canonical alias — RepositoryCapabilityRegistry is the preferred name
# going forward (Platform Contract v2).  CapabilityRegistry is retained
# for backward compatibility with all GA-5A v1 tests and consumers.
RepositoryCapabilityRegistry = CapabilityRegistry
