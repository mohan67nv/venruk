"""
EnrichmentStage — Phase D1.

The canonical pipeline stage for ownership enrichment.

Responsibilities
----------------
1. **Ownership resolution.**  Calls ``OwnershipEngine.enrich_findings()``
   (without a graph) to set ``finding.owner`` and
   ``finding.metadata["ownership_resolution_method"]`` on every finding.
   The resolution follows the locked D1.0 precedence:

       CODEOWNERS → Service Metadata → Git History → Git Blame → Fallback

2. **Ownership graph.**  Calls ``OwnershipGraphBuilder.build()`` to create
   ``TEAM`` and ``OWNER`` nodes, ``OWNS`` edges, and ``RESPONSIBLE_FOR``
   edges with ``AnalysisEvidence`` provenance in the ``KnowledgeGraph``.

3. **Context population.**  Stores the ``OwnershipBuildResult`` on
   ``context.ownership_build_result`` for downstream consumers (Risk
   Attribution, Copilot, Fix Agent).

Constraints
-----------
* **Read-only graph structure before build.**  EnrichmentStage does not
  re-parse ASTs, change reachability verdicts, or touch ``RiskStage`` fields.
* **No Team Metadata.**  The Team Metadata tier remains a placeholder until a
  future phase; precedence is unchanged from D1.0.
* **No Copilot/Fix Agent changes.**  These callers continue to use
  ``OwnershipEngine.get_owner()`` directly; EnrichmentStage does not replace
  them.
* **Graceful degradation.**  If ``context.graph`` is ``None`` (e.g. graph
  stage failed), ownership metadata is still applied to findings; only the
  graph-building step is skipped.

Pipeline position
-----------------
    Discovery → Scanner → Correlation → Graph → *Enrichment* → Risk
"""

from __future__ import annotations

import time

from codecto.pipeline.context import PipelineContext
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class EnrichmentStage:
    """
    Pipeline stage that enriches findings with ownership information and
    materialises ownership nodes/edges in the ``KnowledgeGraph``.
    """

    name = "enrichment"

    def run(self, context: PipelineContext) -> PipelineContext:
        """
        Execute the enrichment stage.

        Args:
            context: The shared pipeline state.  Must have ``context.findings``
                     populated (by ``CorrelationStage``).

        Returns:
            The same ``context`` object with ownership fields populated.
        """
        stage_start = time.perf_counter()
        findings = list(context.findings)

        if not findings:
            logger.debug("enrichment_stage: no findings — skipping")
            # P1.4a: record truthful "skipped" status so pipeline does not
            # overwrite it with "success".
            context.stage_diagnostics[self.name] = {
                "duration_ms": round((time.perf_counter() - stage_start) * 1000, 2),
                "status": "skipped",
            }
            return context

        try:
            return self._run_enrichment(context, findings)
        except Exception as exc:
            msg = f"EnrichmentStage: unexpected error — {exc!r}"
            logger.error(msg)
            context.errors.append(msg)
            # P1.4a: record truthful "failed" status so pipeline does not
            # overwrite it with "success".
            context.stage_diagnostics[self.name] = {
                "duration_ms": round((time.perf_counter() - stage_start) * 1000, 2),
                "status": "failed",
            }
            return context

    # ── Private ───────────────────────────────────────────────────────────────

    def _run_enrichment(
        self,
        context: PipelineContext,
        findings: list,
    ) -> PipelineContext:
        from codecto.intelligence.ownership import OwnershipEngine
        from codecto.intelligence.ownership_graph import OwnershipGraphBuilder

        # ── Step 1: resolve ownership metadata on findings ────────────────────
        # Pass graph=None: EnrichmentStage delegates all graph mutations to
        # OwnershipGraphBuilder (step 2).  finding.owner and
        # finding.metadata["ownership_resolution_method"] are set here.
        engine = OwnershipEngine(str(context.root_path))
        engine.enrich_findings(findings, graph=None)
        logger.debug(
            "enrichment_stage: ownership resolved",
            findings=len(findings),
        )

        # ── Step 2: build graph nodes/edges (if a graph is available) ─────────
        if context.graph is not None:
            result = OwnershipGraphBuilder(context.graph).build(findings)
            context.ownership_build_result = result
            logger.debug(
                "enrichment_stage: graph built",
                team_nodes=len(result.team_node_ids),
                owner_nodes=len(result.owner_node_ids),
                owns_edges=result.owns_edge_count,
                responsible_for_edges=result.responsible_for_edge_count,
            )
        else:
            logger.debug(
                "enrichment_stage: no graph — skipping graph build"
            )

        return context
