"""
RepositoryIntelligenceEngine — GA-5A.

The orchestrator for all repository intelligence capabilities.

Architecture
------------
    Consumer
        ↓
    RepositoryIntelligenceEngine(registry)
        ↓  engine.run(knowledge)
    Capability 1 → observations, patterns, recommendations
    Capability 2 → observations, patterns, recommendations
    ...
    Capability N → observations, patterns, recommendations
        ↓
    Insight synthesis (cross-capability)
        ↓
    RepositoryIntelligenceResult

Design contract
---------------
- The engine is immutable after construction.
- Capabilities are registered before run() is called.
- Each capability runs independently; failures are isolated.
- run() never raises; errors are captured in CapabilityDiagnostics.
- The engine calls capability.can_run() before capability.run().
- Insight synthesis happens after all capabilities complete.
- The engine accepts Trust Foundation parameters (identity_context,
  audit_emitter) as optional — following TF-1 engine integration contract.
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from venruk.intelligence.repository.models import (
    CapabilityDiagnostics,
    CapabilityStatus,
    InsightKind,
    ObservationKind,
    RepositoryInsight,
    RepositoryIntelligenceMetrics,
    RepositoryIntelligenceResult,
    RepositoryObservation,
    RepositoryPattern,
    RepositoryRecommendation,
)
from venruk.intelligence.repository.registry import CapabilityRegistry

if TYPE_CHECKING:
    from venruk.intelligence.repository.capability import RepositoryCapability
    from venruk.intelligence.repository.knowledge import RepositoryKnowledge


class RepositoryIntelligenceEngine:
    """
    Orchestrator for repository intelligence capabilities.

    Constructs a RepositoryIntelligenceResult by running all registered
    capabilities against a RepositoryKnowledge instance, then synthesizing
    cross-capability insights.

    Parameters
    ----------
    registry:
        CapabilityRegistry containing all capabilities to run.
        If None, an empty registry is created.
    identity_context:
        Optional TF-1 identity context (future use).
    audit_emitter:
        Optional TF-1 audit emitter (future use).

    Usage
    -----
    ::

        registry = CapabilityRegistry()
        registry.register(SecurityHotspotCapability())
        registry.register(OwnershipGapCapability())

        engine = RepositoryIntelligenceEngine(registry)
        result = engine.run(knowledge)

        for rec in result.top_recommendations(5):
            print(rec.priority, rec.title)
    """

    ENGINE_VERSION = "repository-intelligence/1.0"

    def __init__(
        self,
        registry: CapabilityRegistry | None = None,
        *,
        identity_context: Any = None,
        audit_emitter: Any = None,
    ) -> None:
        self._registry = registry if registry is not None else CapabilityRegistry()
        self._identity_context = identity_context
        self._audit_emitter = audit_emitter

    # ── Registration shortcut ────────────────────────────────────────────────

    def register(self, capability: "RepositoryCapability") -> None:
        """Convenience: register a capability in the engine's registry."""
        self._registry.register(capability)

    def capabilities(self) -> list["RepositoryCapability"]:
        """Return all registered capabilities."""
        return self._registry.all_capabilities()

    # ── Engine run ────────────────────────────────────────────────────────────

    def run(self, knowledge: "RepositoryKnowledge") -> RepositoryIntelligenceResult:
        """
        Execute all registered capabilities and return the intelligence result.

        Capabilities run in registration order.  Failures are isolated:
        a failing capability produces a CapabilityDiagnostics with
        status=FAILED and does not abort the run.

        Parameters
        ----------
        knowledge:
            RepositoryKnowledge providing the read-only intelligence surface.

        Returns
        -------
        RepositoryIntelligenceResult (always — never raises).
        """
        run_start = time.monotonic()

        all_observations: list[RepositoryObservation] = []
        all_patterns: list[RepositoryPattern] = []
        all_recommendations: list[RepositoryRecommendation] = []
        diagnostics: list[CapabilityDiagnostics] = []

        succeeded = skipped = failed = 0

        for cap in self._registry.all_capabilities():
            cap_start = time.monotonic()
            warnings: list[str] = []

            if not cap.can_run(knowledge):
                diagnostics.append(CapabilityDiagnostics(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.SKIPPED,
                    duration_ms=0.0,
                ))
                skipped += 1
                continue

            try:
                outputs = cap.run(knowledge)
                cap_duration = (time.monotonic() - cap_start) * 1000.0

                obs_count = pat_count = rec_count = 0
                for item in outputs:
                    if isinstance(item, RepositoryObservation):
                        all_observations.append(item)
                        obs_count += 1
                    elif isinstance(item, RepositoryPattern):
                        all_patterns.append(item)
                        pat_count += 1
                    elif isinstance(item, RepositoryRecommendation):
                        all_recommendations.append(item)
                        rec_count += 1

                diagnostics.append(CapabilityDiagnostics(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.SUCCESS,
                    duration_ms=cap_duration,
                    observation_count=obs_count,
                    pattern_count=pat_count,
                    recommendation_count=rec_count,
                    warnings=tuple(warnings),
                ))
                succeeded += 1

            except Exception as exc:
                cap_duration = (time.monotonic() - cap_start) * 1000.0
                diagnostics.append(CapabilityDiagnostics(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.FAILED,
                    duration_ms=cap_duration,
                    error_message=str(exc),
                ))
                failed += 1

        # Synthesize cross-capability insights
        insights = self._synthesize_insights(
            all_observations, all_patterns, knowledge
        )

        total_duration = (time.monotonic() - run_start) * 1000.0
        metrics = RepositoryIntelligenceMetrics(
            total_observations=len(all_observations),
            total_patterns=len(all_patterns),
            total_insights=len(insights),
            total_recommendations=len(all_recommendations),
            capabilities_run=len(self._registry),
            capabilities_succeeded=succeeded,
            capabilities_skipped=skipped,
            capabilities_failed=failed,
            total_duration_ms=total_duration,
            findings_analyzed=knowledge.total_findings,
        )

        return RepositoryIntelligenceResult(
            observations=tuple(all_observations),
            patterns=tuple(all_patterns),
            insights=tuple(insights),
            recommendations=tuple(all_recommendations),
            diagnostics=tuple(diagnostics),
            metrics=metrics,
            scan_id=knowledge.scan_id,
            produced_at=datetime.now(UTC),
            engine_version=self.ENGINE_VERSION,
        )

    # ── Insight synthesis ─────────────────────────────────────────────────────

    def _synthesize_insights(
        self,
        observations: list[RepositoryObservation],
        patterns: list[RepositoryPattern],
        knowledge: "RepositoryKnowledge",
    ) -> list[RepositoryInsight]:
        """
        Synthesize cross-capability insights from observations and patterns.

        This is the GA-5A baseline synthesizer.  It produces structural
        insights (hotspots, coverage, risk summary) without semantic analysis.
        Future GA-5B+ capabilities will add richer synthesis here.
        """
        insights: list[RepositoryInsight] = []

        # Insight 1: Risk posture summary
        risk_summary = knowledge.risk_summary()
        if risk_summary.total_findings > 0:
            insights.append(RepositoryInsight(
                insight_id=f"insight.risk_posture.{knowledge.scan_id}",
                kind=InsightKind.SUMMARY,
                title=f"Repository risk posture: Grade {knowledge.grade}",
                description=(
                    f"{risk_summary.total_findings} findings across the codebase. "
                    f"{risk_summary.reachable_findings} are reachable from external entry points. "
                    f"Mean risk score: {risk_summary.mean_risk_score:.1f}/10.0. "
                    f"Analysis complete: {risk_summary.analysis_complete}."
                ),
                confidence=1.0,
                supporting_observation_ids=tuple(
                    o.observation_id for o in observations
                    if o.kind == ObservationKind.SECURITY
                )[:10],
            ))

        # Insight 2: Security hotspot (file with most security observations)
        file_obs_counts: dict[str, int] = {}
        for obs in observations:
            if obs.kind == ObservationKind.SECURITY:
                for fp in obs.affected_files:
                    file_obs_counts[fp] = file_obs_counts.get(fp, 0) + 1
        if file_obs_counts:
            hotspot = max(file_obs_counts, key=file_obs_counts.__getitem__)
            insights.append(RepositoryInsight(
                insight_id=f"insight.security_hotspot.{abs(hash(hotspot)) % 10**8}",
                kind=InsightKind.HOTSPOT,
                title=f"Security hotspot: {hotspot}",
                description=(
                    f"{file_obs_counts[hotspot]} security observations concentrated "
                    f"in {hotspot}. This file warrants priority review."
                ),
                confidence=0.9,
                affected_files=(hotspot,),
                supporting_observation_ids=tuple(
                    o.observation_id for o in observations
                    if hotspot in o.affected_files
                )[:5],
            ))

        # Insight 3: Pattern density
        if len(patterns) >= 2:
            most_common = max(patterns, key=lambda p: p.occurrence_count)
            insights.append(RepositoryInsight(
                insight_id=f"insight.dominant_pattern.{most_common.pattern_id}",
                kind=InsightKind.TREND,
                title=f"Dominant pattern: {most_common.name}",
                description=(
                    f"'{most_common.name}' appears {most_common.occurrence_count} "
                    f"times — the most recurring pattern in this scan. "
                    f"Addressing it systematically would eliminate {most_common.occurrence_count} occurrences."
                ),
                confidence=most_common.confidence,
                supporting_pattern_ids=(most_common.pattern_id,),
            ))

        return insights
