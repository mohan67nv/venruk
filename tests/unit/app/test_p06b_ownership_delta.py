"""
P0.6b — Ownership delta-enrichment characterization tests.

TDD: written BEFORE the implementation.

After P0.6b, ScanService.scan() must:

  1. NOT re-enrich scanner findings (already enriched by EnrichmentStage).
  2. Still enrich tech-debt findings added after the pipeline.
  3. Pass ONLY the tech-debt delta to the post-pipeline OwnershipEngine call.
  4. Skip OwnershipEngine entirely when there are no tech-debt findings.
  5. Preserve finding.owner values produced by EnrichmentStage.
  6. Preserve ownership_resolution_method metadata produced by EnrichmentStage.

Groups
------
1. Source-inspection: scan_service.py must not pass all_findings to enrich  — 2 tests
2. Delta boundary: correct slice captured before/after tech-debt append     — 2 tests
3. Behavioral equivalence: owner / method values unchanged                  — 2 tests
4. Skip guard: no engine instantiation when tech-debt list is empty         — 1 test

Total: 7 tests
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path
from unittest.mock import MagicMock, call, patch

import pytest

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)


# ──────────────────────────────────────────────────────────────────────────────
# Shared helpers
# ──────────────────────────────────────────────────────────────────────────────

def _make_finding(
    fid: str = "F001",
    file_path: str = "src/app.py",
    scanner: str = "sast",
) -> Finding:
    return Finding(
        id=fid,
        title="Test finding",
        description="desc",
        severity=Severity.HIGH,
        category=FindingCategory.SECURITY,
        confidence=ConfidenceLevel.HIGH,
        location=Location(file_path=file_path, start_line=1, end_line=1),
        rule_id="TEST-001",
        scanner=scanner,
    )


# ──────────────────────────────────────────────────────────────────────────────
# 1. Source inspection — scan_service.py must not call enrich on all_findings
# ──────────────────────────────────────────────────────────────────────────────


class TestScanServiceSourceInspection:
    """
    Inspect the scan_service.py source to verify the implementation
    passes only the tech-debt delta, not all_findings, to enrich_findings().
    """

    def _get_scan_service_src(self) -> str:
        import codecto.app.scan_service as mod
        return inspect.getsource(mod)

    def test_enrich_findings_not_called_with_all_findings(self) -> None:
        """
        After P0.6b, the post-pipeline enrich_findings() call must NOT
        receive 'all_findings' as its argument.  It must receive the
        tech-debt delta slice.
        """
        src = self._get_scan_service_src()
        tree = ast.parse(src)

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if not (isinstance(func, ast.Attribute) and func.attr == "enrich_findings"):
                continue
            # Found an enrich_findings() call — check its first positional arg
            if not node.args:
                continue
            first_arg = node.args[0]
            if isinstance(first_arg, ast.Name) and first_arg.id == "all_findings":
                pytest.fail(
                    "scan_service.py still passes 'all_findings' to "
                    "enrich_findings(). After P0.6b it must pass only the "
                    "tech-debt delta (e.g. 'tech_debt_findings')."
                )

    def test_scan_service_captures_scanner_findings_count(self) -> None:
        """
        After P0.6b, scan_service.py must record the boundary index
        (e.g. scanner_findings_count) immediately after
        'all_findings = list(context.findings)'.
        """
        src = self._get_scan_service_src()
        # The boundary variable must exist in the source.
        # We accept any name that contains 'scanner' and 'count' or 'boundary' or 'index'.
        has_boundary = (
            "scanner_findings_count" in src
            or "scanner_count" in src
            or "_scanner_findings_count" in src
        )
        assert has_boundary, (
            "scan_service.py does not capture a scanner-findings boundary index. "
            "After P0.6b a variable like 'scanner_findings_count = len(all_findings)' "
            "must be set immediately after 'all_findings = list(context.findings)'."
        )


# ──────────────────────────────────────────────────────────────────────────────
# 2. Delta boundary — correct findings passed to post-pipeline engine
# ──────────────────────────────────────────────────────────────────────────────


class TestDeltaBoundary:
    """
    Mock the post-pipeline OwnershipEngine to capture exactly which
    findings it receives.  It must receive only tech-debt findings.
    """

    def _run_scan_with_spy(self, tmp_path: Path) -> tuple[list[Finding], list[Finding]]:
        """
        Run ScanService.scan() with OwnershipEngine.enrich_findings spied on.

        Returns:
            (scanner_findings, tech_debt_findings_captured_by_engine)
        """
        from codecto.app.scan_service import ScanService

        captured: list[list[Finding]] = []

        original_enrich = None

        def spy_enrich(self_engine, findings, graph=None):
            captured.append(list(findings))
            if original_enrich is not None:
                original_enrich(self_engine, findings, graph)

        from codecto.intelligence import ownership as own_mod

        original_enrich = own_mod.OwnershipEngine.enrich_findings.__wrapped__ \
            if hasattr(own_mod.OwnershipEngine.enrich_findings, "__wrapped__") \
            else own_mod.OwnershipEngine.enrich_findings

        with patch.object(own_mod.OwnershipEngine, "enrich_findings", spy_enrich):
            svc = ScanService(root_path=tmp_path)
            result = svc.scan()

        # First call is EnrichmentStage, last call(s) are post-pipeline.
        # We want the LAST call from ScanService (post-pipeline).
        # captured[0] = EnrichmentStage call
        # captured[-1] = post-pipeline call (if it happened)
        scanner_findings = [
            f for f in result.findings
            if f.scanner != "tech-debt"
        ]
        tech_debt_captured = captured[-1] if len(captured) > 1 else []
        return scanner_findings, tech_debt_captured

    def test_post_pipeline_engine_does_not_receive_scanner_findings(
        self, tmp_path: Path
    ) -> None:
        """
        The post-pipeline enrich_findings() call must not include any
        findings from the original scanner set (those are already enriched
        by EnrichmentStage).
        """
        from codecto.app.scan_service import ScanService
        from codecto.intelligence import ownership as own_mod

        # Track every enrich_findings call and its argument lengths
        call_args: list[int] = []

        real_enrich = own_mod.OwnershipEngine.enrich_findings

        def recording_enrich(self_engine, findings, graph=None):
            call_args.append(len(findings))
            real_enrich(self_engine, findings, graph=graph)

        with patch.object(own_mod.OwnershipEngine, "enrich_findings", recording_enrich):
            svc = ScanService(root_path=tmp_path)
            result = svc.scan()

        scanner_finding_count = sum(
            1 for f in result.findings if f.scanner != "tech-debt"
        )

        if len(call_args) >= 2:
            # call_args[0] = EnrichmentStage (scanner findings only)
            # call_args[-1] = post-pipeline (tech-debt only, after P0.6b)
            post_pipeline_count = call_args[-1]
            assert post_pipeline_count <= scanner_finding_count or post_pipeline_count == 0, (
                f"Post-pipeline enrich_findings received {post_pipeline_count} findings. "
                f"Scanner findings count is {scanner_finding_count}. "
                f"The post-pipeline pass must not re-enrich scanner findings."
            )
            # After P0.6b: post-pipeline count must equal tech-debt findings count,
            # which is <= total - scanner_count and NOT equal to total.
            total_findings = len(result.findings)
            tech_debt_count = total_findings - scanner_finding_count
            assert post_pipeline_count == tech_debt_count, (
                f"Post-pipeline enrich_findings received {post_pipeline_count} findings "
                f"but only {tech_debt_count} tech-debt findings exist. "
                f"Must pass delta only."
            )

    def test_tech_debt_findings_receive_owner_from_post_pipeline_pass(
        self, tmp_path: Path
    ) -> None:
        """
        Tech-debt findings appended by TechDebtPredictor must still have
        finding.owner set after the post-pipeline pass.
        """
        from codecto.app.scan_service import ScanService

        svc = ScanService(root_path=tmp_path)
        result = svc.scan()

        tech_debt = [f for f in result.findings if f.scanner == "tech-debt"]
        for td in tech_debt:
            assert td.owner is not None, (
                f"Tech-debt finding {td.id!r} has no owner after scan(). "
                "The post-pipeline ownership pass must still enrich tech-debt findings."
            )


# ──────────────────────────────────────────────────────────────────────────────
# 3. Behavioral equivalence — owner and method values unchanged
# ──────────────────────────────────────────────────────────────────────────────


class TestOwnershipValuePreservation:
    """
    The owner and ownership_resolution_method assigned by EnrichmentStage
    must be identical after scan() completes.

    P0.6b must not change any ownership output — only skip redundant work.
    """

    def test_scanner_findings_owner_set_by_enrichment_stage_unchanged(
        self, tmp_path: Path
    ) -> None:
        """
        Spy on EnrichmentStage-level enrich_findings to record owner values,
        then compare against final result.findings owners.
        Scanner findings must have identical owners before and after
        the post-pipeline pass.
        """
        from codecto.app.scan_service import ScanService
        from codecto.intelligence import ownership as own_mod

        # owners set during EnrichmentStage (first call)
        owners_after_enrichment_stage: dict[str, str | None] = {}
        call_count = [0]

        real_enrich = own_mod.OwnershipEngine.enrich_findings

        def recording_enrich(self_engine, findings, graph=None):
            real_enrich(self_engine, findings, graph=graph)
            if call_count[0] == 0:
                # First call = EnrichmentStage
                for f in findings:
                    owners_after_enrichment_stage[f.id] = f.owner
            call_count[0] += 1

        with patch.object(own_mod.OwnershipEngine, "enrich_findings", recording_enrich):
            svc = ScanService(root_path=tmp_path)
            result = svc.scan()

        # Compare final owners for scanner findings
        scanner_findings = {
            f.id: f.owner
            for f in result.findings
            if f.scanner != "tech-debt"
        }

        for fid, pre_owner in owners_after_enrichment_stage.items():
            post_owner = scanner_findings.get(fid)
            assert pre_owner == post_owner, (
                f"Finding {fid!r}: owner changed from {pre_owner!r} "
                f"to {post_owner!r} during post-pipeline pass. "
                "P0.6b must be behavior-neutral."
            )

    def test_ownership_resolution_method_unchanged_after_scan(
        self, tmp_path: Path
    ) -> None:
        """
        ownership_resolution_method metadata set by EnrichmentStage must
        be identical after scan() completes.
        """
        from codecto.app.scan_service import ScanService
        from codecto.intelligence import ownership as own_mod

        methods_after_enrichment: dict[str, str] = {}
        call_count = [0]

        real_enrich = own_mod.OwnershipEngine.enrich_findings

        def recording_enrich(self_engine, findings, graph=None):
            real_enrich(self_engine, findings, graph=graph)
            if call_count[0] == 0:
                for f in findings:
                    method = f.metadata.get("ownership_resolution_method", "")
                    methods_after_enrichment[f.id] = method
            call_count[0] += 1

        with patch.object(own_mod.OwnershipEngine, "enrich_findings", recording_enrich):
            svc = ScanService(root_path=tmp_path)
            result = svc.scan()

        scanner_findings = {
            f.id: f.metadata.get("ownership_resolution_method", "")
            for f in result.findings
            if f.scanner != "tech-debt"
        }

        for fid, pre_method in methods_after_enrichment.items():
            post_method = scanner_findings.get(fid, "")
            assert pre_method == post_method, (
                f"Finding {fid!r}: ownership_resolution_method changed from "
                f"{pre_method!r} to {post_method!r}. P0.6b must be behavior-neutral."
            )


# ──────────────────────────────────────────────────────────────────────────────
# 4. Skip guard — OwnershipEngine not instantiated when no tech-debt findings
# ──────────────────────────────────────────────────────────────────────────────


class TestSkipGuard:
    """
    When TechDebtPredictor returns zero god classes and zero chokepoints,
    the tech-debt delta is empty.  In that case no OwnershipEngine should
    be instantiated for the post-pipeline pass.
    """

    def test_no_engine_instantiation_when_no_tech_debt_findings(
        self, tmp_path: Path
    ) -> None:
        """
        With an empty TechDebtReport, the post-pipeline OwnershipEngine
        instantiation must be skipped entirely.
        """
        from codecto.app.scan_service import ScanService
        from codecto.intelligence import ownership as own_mod

        instantiation_count = [0]
        original_init = own_mod.OwnershipEngine.__init__

        def counting_init(self_engine, repo_root):
            instantiation_count[0] += 1
            original_init(self_engine, repo_root)

        # Mock TechDebtPredictor to return an empty report
        from codecto.intelligence.tech_debt import TechDebtReport

        empty_report = TechDebtReport(god_classes=[], chokepoints=[], average_coupling=0.0)

        with patch.object(own_mod.OwnershipEngine, "__init__", counting_init):
            with patch(
                "codecto.intelligence.tech_debt.TechDebtPredictor.predict",
                return_value=empty_report,
            ):
                svc = ScanService(root_path=tmp_path)
                svc.scan()

        # EnrichmentStage always creates one instance.
        # Post-pipeline must NOT create a second instance when delta is empty.
        assert instantiation_count[0] <= 1, (
            f"OwnershipEngine was instantiated {instantiation_count[0]} times. "
            "When there are no tech-debt findings the post-pipeline "
            "instantiation must be skipped (guard: if tech_debt_findings)."
        )
