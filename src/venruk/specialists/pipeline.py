"""Specialist execution pipeline — Finding → PlatformResult."""
from __future__ import annotations

import time
from datetime import UTC, datetime

from venruk.core.models import Finding, ProjectManifest, ScanContext, ScanResult
from venruk.platform import PlatformDiagnostics, PlatformMetrics, PlatformResult
from venruk.specialists.builtin import load_builtin_specialists
from venruk.specialists.evidence import EvidenceCollector
from venruk.specialists.models import SpecialistAnalysisPayload, SpecialistRecommendation
from venruk.specialists.registry import SpecialistRegistry, get_specialist_registry
from venruk.specialists.selector import SpecialistSelector
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class SpecialistAnalysisPipeline:
    """
    Execute specialist analysis on scan findings.

    Pipeline stages:
      1. Specialist selection
      2. Evidence collection
      3. Analysis
      4. Recommendation assembly
      5. PlatformResult emission
    """

    def __init__(
        self,
        registry: SpecialistRegistry | None = None,
        *,
        collector: EvidenceCollector | None = None,
    ) -> None:
        self._registry = registry or get_specialist_registry()
        self._collector = collector or EvidenceCollector()
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            load_builtin_specialists(self._registry)
            self._loaded = True

    def run(
        self,
        scan_result: ScanResult,
        *,
        repo_id: str | None = None,
        root_path: str | None = None,
    ) -> PlatformResult:
        """Run full specialist pipeline and return PlatformResult."""
        self._ensure_loaded()
        start = time.perf_counter()

        findings = list(scan_result.findings or [])
        repo = repo_id or scan_result.project_name
        root = root_path or "."
        context = ScanContext(
            manifest=ProjectManifest(root_path=root),
        )

        recommendations: list[SpecialistRecommendation] = []
        invoked: set[str] = set()
        skipped = 0
        selector = SpecialistSelector(self._registry)

        for finding in findings:
            specialists = selector.select(finding)
            if not specialists:
                skipped += 1
                continue
            evidence = self._collector.collect(finding, context)
            produced = False
            for specialist in specialists:
                rec = specialist.analyze(finding, evidence, context)
                if rec is None:
                    continue
                recommendations.append(rec)
                invoked.add(specialist.metadata.identifier)
                produced = True
            if not produced:
                skipped += 1

        elapsed_ms = (time.perf_counter() - start) * 1000
        payload = SpecialistAnalysisPayload(
            recommendations=tuple(recommendations),
            findings_analyzed=len(findings),
            specialists_invoked=tuple(sorted(invoked)),
            skipped_findings=skipped,
        )

        logger.info(
            "specialist_pipeline_complete",
            findings=len(findings),
            recommendations=len(recommendations),
            specialists=len(invoked),
            elapsed_ms=round(elapsed_ms, 2),
        )

        return PlatformResult(
            scan_id=scan_result.scan_id,
            repo_id=repo,
            produced_at=datetime.now(UTC),
            diagnostics=PlatformDiagnostics(),
            metrics=PlatformMetrics(total_time_ms=elapsed_ms),
            payload=payload,
        )

    def run_on_findings(
        self,
        findings: list[Finding],
        *,
        scan_id: str = "",
        repo_id: str = "",
        root_path: str = ".",
    ) -> PlatformResult:
        """Convenience entry for a bare finding list."""
        from venruk.core.models import ScanResult

        stub = ScanResult(
            project_name=repo_id,
            findings=findings,
            scanners_run=[],
            scan_id=scan_id,
        )
        return self.run(stub, repo_id=repo_id, root_path=root_path)
