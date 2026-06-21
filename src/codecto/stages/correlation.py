"""
CorrelationStage — ignore filtering, deduplication, and root-cause correlation.

Responsibility boundary
-----------------------
This stage owns exactly these PipelineContext fields:
  - findings
  - correlation_stats

Input  : context with scanner_findings (raw merged scanner + cached output),
         ignore_manager, and root_path all set by upstream stages.
Output : context with findings (the canonical post-correlation list) and
         correlation_stats (diagnostic counters) populated.

Behaviour preserved from the original Orchestrator / ScannerStage:
  1. Ignore-filter scanner_findings through IgnoreManager inline comments
     and .codectoignore patterns.
  2. Deduplicate by fingerprint (first-seen wins).
  3. Run CorrelationEngine to group related findings and produce root-cause
     synthetic findings.

This stage does NOT:
  - execute scanners
  - build the knowledge graph
  - run tech-debt, ownership, AI validation, or risk scoring
  - mutate scanner severity

Future consumers of context.findings:
  - GraphStage    (Phase 2) — indexes findings into the knowledge graph
  - EnrichmentStage (Phase 3) — adds ownership, AI annotations
  - RiskStage       (Phase 3) — scores and prioritises
  - ReportingStage  (Phase 4) — renders output artifacts
  - Reachability    (future)  — annotates context.findings with path metadata
  - Attack Paths    (future)  — traverses graph against context.findings
  - Blast Radius    (future)  — scopes impact from context.findings leaves
  - Copilot / AI Memory (future) — queries context.findings + graph together
"""

from __future__ import annotations

from codecto.core.models import Finding
from codecto.pipeline.context import PipelineContext
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class CorrelationStage:
    """
    Normalises the raw scanner output into the canonical finding list.

    Steps (in order, matching original Orchestrator behaviour exactly):
      1. Ignore-filter via IgnoreManager (inline ``# nosec`` / ``.codectoignore``).
      2. Deduplicate by fingerprint (keeps first occurrence).
      3. Correlate — group dependency clusters, file hotspots, and
         systemic rule violations into synthetic root-cause findings.

    Produces ``context.findings`` and ``context.correlation_stats``.
    """

    name = "correlation"

    def run(self, context: PipelineContext) -> PipelineContext:
        raw = list(context.scanner_findings)
        raw_count = len(raw)

        filtered = self._filter_ignored(raw, context)
        ignored_count = raw_count - len(filtered)

        deduped = self._deduplicate(filtered)
        dedup_removed = len(filtered) - len(deduped)

        correlated = self._correlate(deduped)
        root_causes_created = sum(1 for f in correlated if f.is_root_cause)

        context.findings = correlated
        context.correlation_stats = {
            "raw_count": raw_count,
            "ignored_count": ignored_count,
            "dedup_removed": dedup_removed,
            "root_causes_created": root_causes_created,
            "final_count": len(correlated),
        }

        logger.info(
            "correlation_stage_complete",
            raw=raw_count,
            ignored=ignored_count,
            dedup_removed=dedup_removed,
            root_causes=root_causes_created,
            final=len(correlated),
        )
        return context

    # ── Helpers (moved verbatim from ScannerStage) ────────────────────────────

    def _filter_ignored(
        self,
        findings: list[Finding],
        context: PipelineContext,
    ) -> list[Finding]:
        """Remove findings suppressed via inline comments or .codectoignore."""
        if context.ignore_manager is None:
            return findings
        return [f for f in findings if not context.ignore_manager.is_finding_ignored(f)]

    def _deduplicate(self, findings: list[Finding]) -> list[Finding]:
        """Remove duplicate findings by fingerprint (keeps first occurrence)."""
        seen: set[str] = set()
        unique: list[Finding] = []

        for finding in findings:
            if finding.fingerprint and finding.fingerprint in seen:
                continue
            if finding.fingerprint:
                seen.add(finding.fingerprint)
            unique.append(finding)

        removed = len(findings) - len(unique)
        if removed > 0:
            logger.debug("findings_deduplicated", removed=removed)

        return unique

    def _correlate(self, findings: list[Finding]) -> list[Finding]:
        """Apply root-cause correlation across deduplicated findings."""
        from codecto.intelligence.correlation import CorrelationEngine

        return CorrelationEngine().correlate(findings)
