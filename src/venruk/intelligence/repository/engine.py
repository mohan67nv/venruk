"""
RepositoryIntelligenceEngine — GA-5A Platform Contract v2.

Orchestrator for all repository intelligence capabilities.

Architecture
------------
    Consumer
        ↓
    RepositoryIntelligenceEngine(registry, budget, policy)
        ↓  engine.run(knowledge)
    Capability 1 → CapabilityResult(observations, patterns, recommendations)
    Capability 2 → CapabilityResult(...)
    ...
    Capability N → CapabilityResult(...)
        ↓
    Insight synthesis (cross-capability, baseline only in GA-5A)
        ↓
    RepositoryIntelligenceResult(
        observations, patterns, insights, recommendations,
        capability_results, knowledge_snapshot,
        repository_diagnostics, repository_metrics
    )

Design contract (Platform Contract v2)
---------------------------------------
- The engine is immutable after construction.
- Each capability runs independently; failures are isolated.
- run() never raises; errors are in RepositoryDiagnostics.
- The engine calls capability.can_run() before capability.run().
- Every run produces a RepositoryKnowledgeSnapshot for reproducibility.
- PerformanceBudget is advisory in GA-5A (enforcement: GA-5M).
- ResourcePolicy defines hard architectural invariants.
- Trust Foundation parameters accepted (identity_context, audit_emitter).

Performance Review
------------------
Time:   O(C × F) — C capabilities, F findings per capability.
Memory: O(O + P + R) — output objects only; no AST/graph copies.
Disk:   0 reads, 0 writes during run().
CPU:    single-threaded in GA-5A; parallelization reserved for GA-5M.
Cache:  indexes pre-built by RepositoryQueryEngine (GA-4D).
"""
from __future__ import annotations

import time
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from venruk.intelligence.repository.models import (
    CapabilityDiagnostics,
    CapabilityResult,
    CapabilityStatus,
    InsightKind,
    ObservationKind,
    RepositoryDiagnostics,
    RepositoryInsight,
    RepositoryIntelligenceResult,
    RepositoryKnowledgeSnapshot,
    RepositoryMetrics,
    RepositoryObservation,
    RepositoryPattern,
    RepositoryRecommendation,
)
from venruk.intelligence.repository.registry import CapabilityRegistry

if TYPE_CHECKING:
    from venruk.intelligence.repository.capability import RepositoryCapability
    from venruk.intelligence.repository.knowledge import RepositoryKnowledge
    from venruk.intelligence.repository.performance import PerformanceBudget, ResourcePolicy


class RepositoryIntelligenceEngine:
    """
    Orchestrator for repository intelligence capabilities.

    Parameters
    ----------
    registry:
        CapabilityRegistry containing all capabilities to run.
        If None, an empty registry is created.
    budget:
        Optional PerformanceBudget (advisory in GA-5A).
    policy:
        Optional ResourcePolicy. Defaults to DEFAULT_RESOURCE_POLICY.
    identity_context:
        Optional TF-1 identity context (future enforcement).
    audit_emitter:
        Optional TF-1 audit emitter (future enforcement).
    """

    ENGINE_VERSION = "repository-intelligence/1.0"

    def __init__(
        self,
        registry: CapabilityRegistry | None = None,
        *,
        budget: "PerformanceBudget | None" = None,
        policy: "ResourcePolicy | None" = None,
        identity_context: Any = None,
        audit_emitter: Any = None,
    ) -> None:
        self._registry = registry if registry is not None else CapabilityRegistry()
        self._budget = budget
        self._policy = policy
        self._identity_context = identity_context
        self._audit_emitter = audit_emitter

    # ── Registration shortcuts ────────────────────────────────────────────────

    def register(self, capability: "RepositoryCapability") -> None:
        self._registry.register(capability)

    def capabilities(self) -> list["RepositoryCapability"]:
        return self._registry.all_capabilities()

    # ── Engine run ────────────────────────────────────────────────────────────

    def run(self, knowledge: "RepositoryKnowledge") -> RepositoryIntelligenceResult:
        """
        Execute all registered capabilities and return the intelligence result.

        Always returns a valid RepositoryIntelligenceResult — never raises.
        Failures are captured in RepositoryDiagnostics.capabilities_failed.
        """
        run_start = time.monotonic()

        all_observations: list[RepositoryObservation] = []
        all_patterns: list[RepositoryPattern] = []
        all_recommendations: list[RepositoryRecommendation] = []
        cap_diagnostics: list[CapabilityDiagnostics] = []
        cap_results: list[CapabilityResult] = []

        succeeded = skipped = failed = 0
        failed_ids: list[str] = []
        skipped_ids: list[str] = []
        run_warnings: list[str] = []
        run_errors: list[str] = []

        for cap in self._registry.all_capabilities():
            cap_start = time.monotonic()

            if not cap.can_run(knowledge):
                diag = CapabilityDiagnostics(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.SKIPPED,
                    duration_ms=0.0,
                )
                cap_diagnostics.append(diag)
                cap_results.append(CapabilityResult(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.SKIPPED,
                    diagnostics=diag,
                ))
                skipped += 1
                skipped_ids.append(cap.capability_id)
                continue

            try:
                outputs = cap.run(knowledge)
                cap_duration = (time.monotonic() - cap_start) * 1000.0

                cap_obs: list[RepositoryObservation] = []
                cap_pat: list[RepositoryPattern] = []
                cap_rec: list[RepositoryRecommendation] = []

                for item in outputs:
                    if isinstance(item, RepositoryObservation):
                        all_observations.append(item)
                        cap_obs.append(item)
                    elif isinstance(item, RepositoryPattern):
                        all_patterns.append(item)
                        cap_pat.append(item)
                    elif isinstance(item, RepositoryRecommendation):
                        all_recommendations.append(item)
                        cap_rec.append(item)

                diag = CapabilityDiagnostics(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.SUCCESS,
                    duration_ms=cap_duration,
                    observation_count=len(cap_obs),
                    pattern_count=len(cap_pat),
                    recommendation_count=len(cap_rec),
                )
                cap_diagnostics.append(diag)
                cap_results.append(CapabilityResult(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.SUCCESS,
                    observations=tuple(cap_obs),
                    patterns=tuple(cap_pat),
                    recommendations=tuple(cap_rec),
                    diagnostics=diag,
                ))
                succeeded += 1

            except Exception as exc:
                cap_duration = (time.monotonic() - cap_start) * 1000.0
                err_msg = str(exc)
                diag = CapabilityDiagnostics(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.FAILED,
                    duration_ms=cap_duration,
                    error_message=err_msg,
                )
                cap_diagnostics.append(diag)
                cap_results.append(CapabilityResult(
                    capability_id=cap.capability_id,
                    status=CapabilityStatus.FAILED,
                    diagnostics=diag,
                ))
                failed += 1
                failed_ids.append(cap.capability_id)
                run_errors.append(f"{cap.capability_id}: {err_msg}")

        # Cross-capability insight synthesis
        insights = self._synthesize_insights(
            all_observations, all_patterns, knowledge
        )

        total_duration = (time.monotonic() - run_start) * 1000.0

        # Knowledge Snapshot — full provenance record
        knowledge_snapshot = RepositoryKnowledgeSnapshot(
            scan_id=knowledge.scan_id,
            engine_version=self.ENGINE_VERSION,
            produced_at=datetime.now(UTC),
        )

        # Run-level diagnostics
        repo_diagnostics = RepositoryDiagnostics(
            analysis_complete=knowledge.analysis_complete,
            truncated=False,
            warnings=tuple(run_warnings),
            errors=tuple(run_errors),
            capabilities_failed=tuple(failed_ids),
            capabilities_skipped=tuple(skipped_ids),
        )

        # Extended performance metrics
        repo_metrics = RepositoryMetrics(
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
            diagnostics=tuple(cap_diagnostics),
            capability_results=tuple(cap_results),
            knowledge_snapshot=knowledge_snapshot,
            repository_diagnostics=repo_diagnostics,
            repository_metrics=repo_metrics,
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
        Baseline cross-capability insight synthesis.

        Produces structural insights (risk posture, hotspot, dominant pattern)
        without semantic analysis.  Runs in O(O + P) time.
        """
        insights: list[RepositoryInsight] = []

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

        if len(patterns) >= 2:
            most_common = max(patterns, key=lambda p: p.occurrence_count)
            insights.append(RepositoryInsight(
                insight_id=f"insight.dominant_pattern.{most_common.pattern_id}",
                kind=InsightKind.TREND,
                title=f"Dominant pattern: {most_common.name}",
                description=(
                    f"'{most_common.name}' appears {most_common.occurrence_count} "
                    f"times — the most recurring pattern in this scan. "
                    f"Addressing it systematically would eliminate "
                    f"{most_common.occurrence_count} occurrences."
                ),
                confidence=most_common.confidence,
                supporting_pattern_ids=(most_common.pattern_id,),
            ))

        return insights
