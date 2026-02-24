"""
RepositoryCapability — Abstract Base Class for all intelligence capabilities.

Every capability that plugs into the RepositoryIntelligenceEngine must
subclass RepositoryCapability and implement run().

Design contract
---------------
- Capabilities are stateless.  All state is in RepositoryKnowledge.
- Capabilities never access the filesystem, store, or JSON directly.
- Capabilities receive a RepositoryKnowledge object and return observations.
- Capabilities declare their prerequisites; the engine skips them if unmet.
- Capabilities are registered by ID; duplicate IDs are rejected.
- Capabilities must declare whether they modify shared state (they must not).

Capability lifecycle
--------------------
  1. Registered in CapabilityRegistry at startup.
  2. Engine calls capability.can_run(knowledge) to check prerequisites.
  3. If can_run() is True, engine calls capability.run(knowledge).
  4. run() returns list[RepositoryObservation | RepositoryPattern | RepositoryRecommendation].
  5. Engine collects all outputs and produces RepositoryIntelligenceResult.

Trust Foundation integration
-----------------------------
Capabilities accept optional identity_context and audit_emitter parameters
following the TF-1 engine integration contract.  When not provided (dev mode),
they proceed without audit or identity enforcement.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.intelligence.repository.knowledge import RepositoryKnowledge
    from venruk.intelligence.repository.models import (
        CapabilityDiagnostics,
        RepositoryObservation,
        RepositoryPattern,
        RepositoryRecommendation,
    )

# Type alias for all outputs a capability may emit
CapabilityOutput = "list[RepositoryObservation | RepositoryPattern | RepositoryRecommendation]"


class RepositoryCapability(ABC):
    """
    Abstract base class for repository intelligence capabilities.

    Subclass this to implement a new intelligence capability.  The engine
    will call run() after verifying prerequisites via can_run().

    Class attributes (override in subclass)
    ----------------------------------------
    capability_id : str
        Unique identifier for this capability.  Used for registration,
        deduplication, and diagnostics.  Format: "capability.<name>"
    description : str
        Human-readable description for the capability registry.
    version : str
        Semver version of this capability implementation.
    requires_attack_paths : bool
        True when this capability needs the attack_paths_block.
    requires_findings : bool
        True when this capability needs at least one finding.

    Example
    -------
    ::

        class SecurityHotspotCapability(RepositoryCapability):
            capability_id = "capability.security_hotspot"
            description = "Identifies files with the highest security finding density"
            version = "1.0.0"

            def run(self, knowledge):
                findings_by_file = {}
                for fr in knowledge.engine.find_findings():
                    findings_by_file.setdefault(fr.file_path, []).append(fr)
                hotspot_file, items = max(findings_by_file.items(),
                                          key=lambda kv: len(kv[1]),
                                          default=(None, []))
                if hotspot_file is None:
                    return []
                obs_id = f"hotspot.{abs(hash(hotspot_file)) % 10**8}"
                return [RepositoryObservation(
                    observation_id=obs_id,
                    capability_id=self.capability_id,
                    kind=ObservationKind.SECURITY,
                    title=f"Security hotspot: {hotspot_file}",
                    description=f"{len(items)} findings in {hotspot_file}",
                    affected_files=(hotspot_file,),
                )]
    """

    # Class-level metadata — override in every subclass
    capability_id: str = "capability.base"
    description: str = "Base capability (not intended for direct use)"
    version: str = "1.0.0"
    requires_attack_paths: bool = False
    requires_findings: bool = True

    @abstractmethod
    def run(self, knowledge: "RepositoryKnowledge") -> "CapabilityOutput":
        """
        Execute this capability against the given repository knowledge.

        Parameters
        ----------
        knowledge:
            Complete read-only view of the repository's intelligence.
            Use knowledge.engine for querying, knowledge.context for
            raw context access.

        Returns
        -------
        A list of RepositoryObservation, RepositoryPattern, and/or
        RepositoryRecommendation objects.  Return [] if nothing was found.
        Never raise; return [] on recoverable errors and set a warning
        in the returned objects' metadata.
        """

    def can_run(self, knowledge: "RepositoryKnowledge") -> bool:
        """
        Return True when this capability's prerequisites are satisfied.

        The default implementation checks requires_findings and
        requires_attack_paths.  Override for additional prerequisites.
        """
        if self.requires_findings and not knowledge.has_findings:
            return False
        if self.requires_attack_paths and not knowledge.has_attack_paths:
            return False
        return True

    def describe(self) -> dict[str, Any]:
        """Return a human-readable description dict for the registry."""
        return {
            "capability_id": self.capability_id,
            "description": self.description,
            "version": self.version,
            "requires_attack_paths": self.requires_attack_paths,
            "requires_findings": self.requires_findings,
        }
