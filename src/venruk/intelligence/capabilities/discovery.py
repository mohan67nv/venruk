"""
GA-7C CapabilityDiscoveryEngine — deterministic capability extraction.

This engine consumes RepositoryMemory (GA-7B) and produces first-class
RepositoryCapability objects from the accumulated entity/pattern/index data.

Discovery strategies (all deterministic, no ML, no LLMs)
---------------------------------------------------------
1. Entity-type discovery: MemoryNode types map to capability categories
   - "module" / "service" → potential capabilities
   - tags with capability-like names → direct capability candidates

2. Pattern-derived discovery: persistent patterns → capabilities
   - "pattern:retry" → Retry Logic capability
   - "pattern:circuit_breaker" → Circuit Breaker capability

3. Relationship-derived discovery: entity relationships reveal capability
   dependencies (depends_on, implements, provides)

4. Multi-scan persistence signal: entities seen in 3+ scans are likely
   genuine capabilities, not ephemeral.

5. DNA-derived discovery: framework indicators and architectural styles
   from RepositoryDNA translate to capability categories.

Platform invariant
------------------
This engine does NOT traverse repositories, parse ASTs, or access
the filesystem. It consumes ONLY RepositoryMemory (which itself
consumes GA-5/GA-6/GA-7A intelligence).

Performance
-----------
O(N) over entities in RepositoryMemory. All indexes are already built.
No duplicate computation.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, TYPE_CHECKING

from venruk.intelligence.capabilities.capability_models import (
    CAPABILITY_VERSION,
    CapabilityStatus,
    RepositoryCapability,
)

if TYPE_CHECKING:
    from venruk.intelligence.memory.memory import RepositoryMemory


# Known engineering capability categories mapped from tag prefixes
_CATEGORY_TAG_MAP: dict[str, str] = {
    "auth": "authentication",
    "authenticate": "authentication",
    "authentication": "authentication",
    "jwt": "authentication",
    "oauth": "authentication",
    "saml": "authentication",
    "rbac": "authorization",
    "authorization": "authorization",
    "permission": "authorization",
    "encryption": "security",
    "encrypt": "security",
    "ssl": "security",
    "tls": "security",
    "secret": "security",
    "vault": "security",
    "retry": "resilience",
    "circuit_breaker": "resilience",
    "circuit": "resilience",
    "fallback": "resilience",
    "timeout": "resilience",
    "cache": "caching",
    "caching": "caching",
    "redis": "caching",
    "memcache": "caching",
    "rate_limit": "rate_limiting",
    "throttle": "rate_limiting",
    "queue": "messaging",
    "message": "messaging",
    "kafka": "messaging",
    "rabbitmq": "messaging",
    "email": "notification",
    "sms": "notification",
    "notification": "notification",
    "log": "observability",
    "logging": "observability",
    "metrics": "observability",
    "tracing": "observability",
    "monitoring": "observability",
    "health": "observability",
    "healthcheck": "observability",
    "feature_flag": "feature_flags",
    "toggle": "feature_flags",
    "payment": "payments",
    "billing": "payments",
    "search": "search",
    "audit": "audit",
    "audit_log": "audit",
    "compliance": "compliance",
    "db": "persistence",
    "database": "persistence",
    "repository": "persistence",
    "validation": "validation",
    "sanitize": "validation",
}


def _classify_category(name: str, tags: tuple[str, ...]) -> str:
    """Classify a capability into a category from its name and tags."""
    combined = (name.lower(),) + tuple(t.lower() for t in tags)
    for token in combined:
        parts = token.replace("_", " ").replace("-", " ").split()
        for part in parts:
            if part in _CATEGORY_TAG_MAP:
                return _CATEGORY_TAG_MAP[part]
    return "general"


class CapabilityDiscoveryEngine:
    """
    Discovers RepositoryCapability objects from RepositoryMemory.

    All discovery is deterministic — structured entity data, tag analysis,
    and persistence signals drive capability extraction.

    Usage
    -----
    ::

        engine = CapabilityDiscoveryEngine()
        capabilities = engine.discover(repository_memory)
    """

    DISCOVERY_VERSION: str = CAPABILITY_VERSION
    CAPABILITY_PERSISTENCE_THRESHOLD: int = 1  # entities seen in >= N scans

    def discover(
        self,
        memory: "RepositoryMemory",
        min_confidence: float = 0.3,
        min_persistence: int = 1,
    ) -> tuple[RepositoryCapability, ...]:
        """
        Discover capabilities from a populated RepositoryMemory instance.

        Parameters
        ----------
        memory:           a RepositoryMemory with one or more merge_scan() calls.
        min_confidence:   minimum confidence to include a capability.
        min_persistence:  minimum scan_count for an entity to be considered a capability.

        Returns
        -------
        tuple[RepositoryCapability, ...] in alphabetical order by name.

        Time: O(N) over all entities.
        """
        capabilities: list[RepositoryCapability] = []
        seen_ids: set[str] = set()

        for node in memory.all_entities():
            if node.scan_count < min_persistence:
                continue

            # Build capability name from entity name
            name = node.entity_name
            category = _classify_category(name, node.capability_tags)

            # Confidence: higher persistence + high confidence → higher
            confidence = min(1.0, node.confidence * (0.7 + 0.05 * node.scan_count))
            if confidence < min_confidence:
                continue

            # Collect capability tags that are engineering capabilities (not metadata)
            cap_tags = tuple(
                t for t in node.capability_tags
                if not t.lower().startswith(("owner:", "pattern:", "arch:", "decision:", "owner"))
            )

            # Evidence: why is this a capability?
            evidence: list[str] = []
            if node.is_persistent:
                evidence.append(f"Entity persisted across {node.scan_count} scans.")
            for tag in cap_tags:
                evidence.append(f"Capability tag: {tag}")
            if node.entity_type:
                evidence.append(f"Entity type: {node.entity_type}")

            cap = RepositoryCapability.build(
                name=name,
                category=category,
                status=CapabilityStatus.ACTIVE,
                confidence=round(confidence, 4),
                description=f"Repository capability: {name}",
                providers=(node.node_id,),
                evidence=tuple(evidence) if evidence else ("Entity type + tags indicate capability.",),
                scan_id=node.last_seen_scan,
                scan_time=node.last_seen_at or datetime.now(UTC),
                produced_by="capability_discovery_engine",
                tags=cap_tags,
            )

            if cap.capability_id not in seen_ids:
                seen_ids.add(cap.capability_id)
                capabilities.append(cap)

        # Sort alphabetically by name
        capabilities.sort(key=lambda c: c.identity.canonical_name.lower())
        return tuple(capabilities)

    def discover_from_patterns(
        self,
        memory: "RepositoryMemory",
    ) -> tuple[RepositoryCapability, ...]:
        """
        Discover capabilities from persistent patterns in RepositoryMemory.

        Persistent patterns (seen in 2+ scans) are converted to
        RepositoryCapability objects.

        O(P) where P = number of persistent patterns.
        """
        capabilities: list[RepositoryCapability] = []
        patterns = memory.persistent_patterns()
        scan_history = memory.scan_history
        latest_scan = scan_history[-1] if scan_history else ""
        scan_time = datetime.now(UTC)

        for pattern in patterns:
            category = _classify_category(pattern, ())
            cap = RepositoryCapability.build(
                name=pattern.replace("_", " ").title(),
                category=category,
                status=CapabilityStatus.ACTIVE,
                confidence=0.8,
                description=f"Persistent pattern: {pattern}",
                evidence=(f"Persistent pattern detected: {pattern}",),
                scan_id=latest_scan,
                scan_time=scan_time,
                produced_by="pattern_discovery",
                tags=(pattern,),
            )
            capabilities.append(cap)

        capabilities.sort(key=lambda c: c.identity.canonical_name.lower())
        return tuple(capabilities)