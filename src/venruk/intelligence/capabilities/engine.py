"""
GA-7C RepositoryCapabilityEngine — the main orchestrator.

This is the top-level engine that coordinates all GA-7C sub-engines:
  - CapabilityDiscoveryEngine   (discovers capabilities from memory)
  - CapabilityCatalog           (registers and indexes capabilities)
  - DuplicateCapabilityDetector (prevents duplicate work)
  - EngineeringRecommendationEngine (produces actionable recommendations)
  - RepositorySearchEngine      (multi-dimensional search)

The engine consumes RepositoryMemory (GA-7B) and produces a complete
CapabilityIntelligenceResult containing:
  - Discovered capabilities
  - Duplicate reports
  - Engineering recommendations
  - Search functionality
  - Metrics and diagnostics

Platform invariant
------------------
Zero repository traversal. Zero AST parsing. Zero filesystem I/O.
Consumes ONLY RepositoryMemory + its internal indexes.

Usage
-----
::

    memory = RepositoryMemory("repo-1")
    memory.merge_scan(...)
    engine = RepositoryCapabilityEngine()
    result = engine.analyze(memory)
    print(f"Found {result.capability_count} capabilities")
    print(f"{result.duplicate_count} potential duplicates detected")
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from time import monotonic
from typing import Any, TYPE_CHECKING

from venruk.intelligence.capabilities.capability_models import (
    CAPABILITY_VERSION,
    RepositoryCapability,
)
from venruk.intelligence.capabilities.catalog import CapabilityCatalog
from venruk.intelligence.capabilities.discovery import CapabilityDiscoveryEngine
from venruk.intelligence.capabilities.duplicate import (
    DuplicateCapabilityDetector,
    DuplicateReport,
)
from venruk.intelligence.capabilities.recommendation import (
    EngineeringRecommendation,
    EngineeringRecommendationEngine,
)
from venruk.intelligence.capabilities.search import (
    RepositorySearchEngine,
    SearchResult,
)

if TYPE_CHECKING:
    from venruk.intelligence.memory.memory import RepositoryMemory


# ── Result model ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CapabilityIntelligenceResult:
    """
    Complete result from RepositoryCapabilityEngine.analyze().

    Fields
    ------
    repo_id:                repository identifier.
    capabilities:           all discovered capabilities.
    duplicate_reports:      detected duplicate capability reports.
    duplicate_pairs:        internal duplicate pairs for merge recommendations.
    recommendations:        all engineering recommendations.
    catalog:                the populated CapabilityCatalog.
    metrics:                CapabilityEngineMetrics.
    warnings:               non-fatal issues encountered.
    produced_at:            UTC timestamp.
    capability_version:     schema version.
    """
    repo_id: str
    capabilities: tuple[RepositoryCapability, ...] = ()
    duplicate_reports: tuple[DuplicateReport, ...] = ()
    duplicate_pairs: tuple[tuple[str, str], ...] = ()
    recommendations: tuple[EngineeringRecommendation, ...] = ()
    catalog: Any = None
    metrics: "CapabilityEngineMetrics" | None = None
    warnings: tuple[str, ...] = ()
    produced_at: datetime | None = None
    capability_version: str = CAPABILITY_VERSION

    @property
    def capability_count(self) -> int:
        return len(self.capabilities)

    @property
    def duplicate_count(self) -> int:
        return len(self.duplicate_reports)

    @property
    def recommendation_count(self) -> int:
        return len(self.recommendations)

    @property
    def active_capability_count(self) -> int:
        return sum(1 for c in self.capabilities if c.is_active)

    @property
    def deprecated_capability_count(self) -> int:
        return sum(1 for c in self.capabilities if c.is_deprecated)


# ── Metrics ────────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CapabilityEngineMetrics:
    """
    Performance metrics for a RepositoryCapabilityEngine run.

    Fields
    ------
    discovery_time_ms:       time spent in discovery phase.
    catalog_build_time_ms:   time spent building the catalog.
    duplicate_analysis_time_ms: time spent on duplicate detection.
    recommendation_time_ms:  time spent generating recommendations.
    total_time_ms:           total wall-clock time.
    capabilities_discovered: number of capabilities found.
    duplicates_detected:     number of duplicate reports.
    duplicate_pairs_found:   number of internal duplicate pairs.
    recommendations_generated: total recommendations.
    active_capabilities:     active capability count.
    deprecated_capabilities: deprecated capability count.
    capability_version:      schema version.
    """
    discovery_time_ms: float = 0.0
    catalog_build_time_ms: float = 0.0
    duplicate_analysis_time_ms: float = 0.0
    recommendation_time_ms: float = 0.0
    total_time_ms: float = 0.0
    capabilities_discovered: int = 0
    duplicates_detected: int = 0
    duplicate_pairs_found: int = 0
    recommendations_generated: int = 0
    active_capabilities: int = 0
    deprecated_capabilities: int = 0
    capability_version: str = CAPABILITY_VERSION


# ── Diagnostics ────────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CapabilityDiagnostics:
    """
    Per-run diagnostics for RepositoryCapabilityEngine.

    Fields
    ------
    engine_version:    engine version string.
    warnings:          non-fatal issues encountered.
    errors:            fatal issues.
    all_succeeded:     True when every phase completed without errors.
    capability_version: schema version.
    """
    engine_version: str = "capability-engine/1.0"
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    all_succeeded: bool = True
    capability_version: str = CAPABILITY_VERSION


# ── Engine ─────────────────────────────────────────────────────────────────────

class RepositoryCapabilityEngine:
    """
    Main orchestrator for GA-7C Capability Intelligence.

    Consumes RepositoryMemory and produces a complete capability
    intelligence result with discovery, duplicate detection,
    recommendations, and search.

    All phases are deterministic. No ML, no LLMs, no embeddings.
    """

    ENGINE_VERSION: str = "capability-engine/1.0"

    def __init__(self) -> None:
        self._discovery = CapabilityDiscoveryEngine()
        self._catalog: CapabilityCatalog | None = None
        self._detector = DuplicateCapabilityDetector()
        self._recommender = EngineeringRecommendationEngine()
        self._search = RepositorySearchEngine()

    def analyze(
        self,
        memory: "RepositoryMemory",
        min_confidence: float = 0.3,
    ) -> CapabilityIntelligenceResult:
        """
        Run the complete capability intelligence pipeline.

        Phases:
          1. Discover capabilities from RepositoryMemory
          2. Build CapabilityCatalog
          3. Run duplicate detection
          4. Generate engineering recommendations

        Parameters
        ----------
        memory: RepositoryMemory with one or more merge_scan() calls.
        min_confidence: minimum confidence for discovered capabilities.

        Returns
        -------
        CapabilityIntelligenceResult containing all outputs.

        Time: O(N + E + P) where N=entities, E=caps, P=patterns.
        """
        t0 = monotonic()
        warnings: list[str] = []
        repo_id = memory.repo_id

        # Phase 1: Discovery
        t1 = monotonic()
        capabilities: tuple[RepositoryCapability, ...] = ()
        try:
            entity_caps = self._discovery.discover(
                memory, min_confidence=min_confidence
            )
            pattern_caps = self._discovery.discover_from_patterns(memory)
            # Merge — deduplicate by capability_id
            seen: dict[str, RepositoryCapability] = {}
            for cap in entity_caps + pattern_caps:
                if cap.capability_id not in seen:
                    seen[cap.capability_id] = cap
                else:
                    # Keep the one with higher confidence
                    if cap.confidence > seen[cap.capability_id].confidence:
                        seen[cap.capability_id] = cap
            capabilities = tuple(sorted(
                seen.values(), key=lambda c: c.identity.canonical_name.lower()
            ))
        except Exception as exc:
            warnings.append(f"Discovery phase failed: {exc}")
        discovery_ms = (monotonic() - t1) * 1000

        # Phase 2: Catalog
        t2 = monotonic()
        catalog = CapabilityCatalog()
        try:
            catalog.add_all(capabilities)
            self._catalog = catalog
        except Exception as exc:
            warnings.append(f"Catalog build failed: {exc}")
        catalog_ms = (monotonic() - t2) * 1000

        # Phase 3: Duplicate detection (internal)
        t3 = monotonic()
        duplicate_reports: tuple[DuplicateReport, ...] = ()
        duplicate_pairs: tuple[tuple[str, str], ...] = ()
        try:
            duplicate_pairs = self._detector.find_duplicates(catalog, min_similarity=0.65)
        except Exception as exc:
            warnings.append(f"Duplicate detection failed: {exc}")
        dup_ms = (monotonic() - t3) * 1000

        # Phase 4: Recommendations
        t4 = monotonic()
        recommendations: tuple[EngineeringRecommendation, ...] = ()
        try:
            recommendations = self._recommender.all_recommendations(
                catalog=catalog,
                duplicate_pairs=duplicate_pairs,
            )
        except Exception as exc:
            warnings.append(f"Recommendation generation failed: {exc}")
        rec_ms = (monotonic() - t4) * 1000

        total_ms = (monotonic() - t0) * 1000

        metrics = CapabilityEngineMetrics(
            discovery_time_ms=round(discovery_ms, 2),
            catalog_build_time_ms=round(catalog_ms, 2),
            duplicate_analysis_time_ms=round(dup_ms, 2),
            recommendation_time_ms=round(rec_ms, 2),
            total_time_ms=round(total_ms, 2),
            capabilities_discovered=len(capabilities),
            duplicates_detected=len(duplicate_reports),
            duplicate_pairs_found=len(duplicate_pairs),
            recommendations_generated=len(recommendations),
            active_capabilities=sum(1 for c in capabilities if c.is_active),
            deprecated_capabilities=sum(1 for c in capabilities if c.is_deprecated),
        )

        return CapabilityIntelligenceResult(
            repo_id=repo_id,
            capabilities=capabilities,
            duplicate_reports=duplicate_reports,
            duplicate_pairs=duplicate_pairs,
            recommendations=recommendations,
            catalog=catalog,
            metrics=metrics,
            warnings=tuple(warnings),
            produced_at=datetime.now(UTC),
        )

    # ── Public API methods ─────────────────────────────────────────────────────

    @property
    def catalog(self) -> CapabilityCatalog | None:
        return self._catalog

    def search(
        self,
        query: str,
        memory: "RepositoryMemory | None" = None,
        top_n: int = 20,
    ) -> tuple[SearchResult, ...]:
        """
        Search across capabilities, entities, and patterns.

        Requires that analyze() has been called first to populate the catalog.

        O(N + E) search.
        """
        if self._catalog is None:
            return ()
        return self._search.search(query, self._catalog, memory, top_n=top_n)

    def find_capability(self, name: str) -> RepositoryCapability | None:
        """Search for a capability by name in the catalog. O(N)."""
        if self._catalog is None:
            return None
        norm = name.lower().replace(" ", "_")
        for cap in self._catalog.list_capabilities():
            if cap.identity.normalized_name == norm:
                return cap
        return None

    def similar_capabilities(
        self,
        capability_id: str,
        top_n: int = 10,
    ) -> tuple[RepositoryCapability, ...]:
        if self._catalog is None:
            return ()
        return self._catalog.similar_capabilities(capability_id, top_n=top_n)

    def capability_history(self, capability_id: str) -> tuple[RepositoryCapability, ...]:
        if self._catalog is None:
            return ()
        return self._catalog.capability_history(capability_id)

    def knowledge_reuse(
        self,
        query: str,
        memory: "RepositoryMemory",
        top_n: int = 10,
    ) -> Any:
        """Delegate to GA-7B KnowledgeReuseEngine via RepositoryMemory."""
        return memory.knowledge_reuse(query, top_n=top_n)

    def duplicate_check(
        self,
        proposed_name: str,
        proposed_tags: tuple[str, ...] = (),
    ) -> tuple[DuplicateReport, ...]:
        """Check if a proposed capability already exists. O(N)."""
        if self._catalog is None:
            return ()
        return self._detector.analyze(
            self._catalog, proposed_name, proposed_tags
        )

    def list_capabilities(self) -> tuple[RepositoryCapability, ...]:
        if self._catalog is None:
            return ()
        return self._catalog.list_capabilities()

    def capability(self, capability_id: str) -> RepositoryCapability | None:
        if self._catalog is None:
            return None
        return self._catalog.find(capability_id)