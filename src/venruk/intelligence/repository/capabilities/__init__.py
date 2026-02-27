"""
Repository Intelligence Capabilities — GA-5B+.

This package contains all concrete RepositoryCapability implementations.

Capabilities available
----------------------
RepositoryPatternCapability (GA-5B)
    Deterministic structural pattern analysis.
    Detects: repeated rule violations, utility clustering,
    rule hotspots, owner concentration, high-density files,
    naming inconsistencies.
    capability_id: "capability.repository_pattern"
    Requires: findings only. No AST, no graph, no I/O.

Planned (GA-5C through GA-5L)
------------------------------
See PLANNED_CAPABILITIES in venruk.intelligence.repository.registry.

Platform Invariant
------------------
"No intelligence engine is allowed to perform repository traversal
if the Repository Query Engine already exposes the required knowledge."

Every capability in this package MUST enforce this invariant.
"""
from venruk.intelligence.repository.capabilities.pattern import (
    RepositoryPatternCapability,
)
from venruk.intelligence.repository.capabilities.dna import (
    RepositoryDNACapability,
)

__all__ = [
    "RepositoryPatternCapability",
    "RepositoryDNACapability",
]
