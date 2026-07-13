"""
Intelligence Runtime Orchestrator (ADR-002).

Thin composition layer coordinating scan → store → Gen1 → Gen2 → Gen3.
Not a new generation — composition over frozen engines only.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.app.deployment_profile import DeploymentProfile
from venruk.app.scan_service import ScanService
from venruk.core.config import VenrukConfig, load_config
from venruk.core.models import ScanMode, ScanResult
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class OrchestratorStepDiagnostic:
    """One step in the intelligence run pipeline."""

    step: str
    status: str  # ok | skipped | failed
    message: str
    duration_ms: float = 0.0


@dataclass
class IntelligenceRunResult:
    """Unified output from a full intelligence run."""

    scan_result: ScanResult | None
    platform_result: Any | None
    memory_merge_result: Any | None
    scan_id: str
    profile: DeploymentProfile
    specialist_result: Any | None = None
    governance_result: Any | None = None
    review_result: Any | None = None
    diagnostics: list[OrchestratorStepDiagnostic] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors and self.platform_result is not None


class IntelligenceRuntimeOrchestrator:
    """
    Profile-aware coordinator for the full Venruk intelligence loop.

    Parameters
    ----------
    project_root:
        Repository root directory.
    profile:
        Deployment profile; loaded from config when omitted.
    config:
        Optional VenrukConfig override.
    fabric:
        Optional pre-configured EngineeringIntelligenceFabric (Gen2).
    learning:
        Optional pre-configured LearningFabric (Gen3).
    """

    def __init__(
        self,
        project_root: Path,
        *,
        profile: DeploymentProfile | None = None,
        config: VenrukConfig | None = None,
        fabric: Any = None,
        learning: Any = None,
    ) -> None:
        self.project_root = project_root.resolve()
        self.config = config or load_config(self.project_root)
        self.profile = profile or self.config.profile
        self._fabric = fabric
        self._learning = learning

    def run(
        self,
        *,
        scan: bool = True,
        scan_id: str | None = None,
        modules: list[str] | None = None,
        profile_name: str | None = None,
        scan_mode: ScanMode = ScanMode.QUICK,
        persist: bool = True,
    ) -> IntelligenceRunResult:
        """
        Execute scan → store → analyze → memory merge → optional Gen2/Gen3.

        When ``scan=False``, loads the latest scan (or *scan_id*) from store.
        """
        from venruk.core.constants import normalize_scanner_modules
        from venruk.store import StoreFactory

        diagnostics: list[OrchestratorStepDiagnostic] = []
        errors: list[str] = []
        warnings: list[str] = []
        scan_result: ScanResult | None = None
        platform_result = None
        memory_merge_result = None
        specialist_result = None
        governance_result = None
        review_result = None
        effective_scan_id = scan_id or ""

        modules = normalize_scanner_modules(modules) if modules else None

        # ── Step 1: Scan or load ─────────────────────────────────────────────
        store = StoreFactory.create(self.project_root)
        t0 = datetime.now(UTC)

        if scan:
            try:
                service = ScanService(root_path=self.project_root, config=self.config)
                scan_result = service.scan(
                    modules=modules,
                    profile=profile_name,
                    scan_mode=scan_mode,
                    persist=persist,
                )
                effective_scan_id = scan_result.scan_id
                diagnostics.append(
                    OrchestratorStepDiagnostic(
                        step="scan",
                        status="ok",
                        message=f"Scan complete: {len(scan_result.findings)} findings",
                        duration_ms=_elapsed_ms(t0),
                    )
                )
                if persist and service.last_persisted:
                    diagnostics.append(
                        OrchestratorStepDiagnostic(
                            step="store",
                            status="ok",
                            message=f"Persisted scan {effective_scan_id} via ScanService",
                            duration_ms=0.0,
                        )
                    )
                elif persist:
                    diagnostics.append(
                        OrchestratorStepDiagnostic(
                            step="store",
                            status="failed",
                            message="ScanService persist did not complete",
                        )
                    )
                    errors.append("Store persist failed in ScanService")
            except Exception as exc:
                errors.append(f"Scan failed: {exc}")
                diagnostics.append(
                    OrchestratorStepDiagnostic(
                        step="scan", status="failed", message=str(exc)
                    )
                )
                return IntelligenceRunResult(
                    scan_result=None,
                    platform_result=None,
                    memory_merge_result=None,
                    specialist_result=None,
                    scan_id=effective_scan_id,
                    profile=self.profile,
                    diagnostics=diagnostics,
                    errors=errors,
                )
        else:
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="scan",
                    status="skipped",
                    message="Using existing store data (scan=False)",
                )
            )

        # ── Step 1b: Specialist analysis (P5-3 — scan findings, no store required) ─
        specialist_result, spec_diag = _run_specialist_step(
            scan_result,
            repo_id=(
                scan_result.project_name if scan_result else self.project_root.name
            ),
            root_path=str(self.project_root),
        )
        diagnostics.extend(spec_diag)

        # ── Step 1c: Governance / policy evaluation (P5-4) ───────────────────
        governance_result, gov_diag = _run_governance_step(specialist_result)
        diagnostics.extend(gov_diag)

        # ── Step 1d: Review engine (P5-5) ────────────────────────────────────
        review_result, rev_diag = _run_review_step(
            scan_result,
            governance_result,
            repo_id=(
                scan_result.project_name if scan_result else self.project_root.name
            ),
        )
        diagnostics.extend(rev_diag)

        # ── Step 2: Load IntelligenceContext (persist handled by ScanService) ─
        t2 = datetime.now(UTC)
        try:
            from venruk.intelligence.context import IntelligenceContextProvider

            provider = IntelligenceContextProvider(store)
            if scan_id:
                load_result = provider.load_by_id(scan_id)
            else:
                load_result = provider.load_latest()

            if not load_result.ok or load_result.context is None:
                msg = load_result.message or "No intelligence context available"
                errors.append(msg)
                diagnostics.append(
                    OrchestratorStepDiagnostic(
                        step="context", status="failed", message=msg
                    )
                )
                return IntelligenceRunResult(
                    scan_result=scan_result,
                    platform_result=None,
                    memory_merge_result=None,
                    specialist_result=specialist_result,
                    governance_result=governance_result,
                    review_result=review_result,
                    scan_id=effective_scan_id,
                    profile=self.profile,
                    diagnostics=diagnostics,
                    errors=errors,
                )

            ctx = load_result.context
            effective_scan_id = ctx.scan_id
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="context",
                    status="ok",
                    message=f"Loaded context for scan {effective_scan_id}",
                    duration_ms=_elapsed_ms(t2),
                )
            )
        except Exception as exc:
            errors.append(f"Context load failed: {exc}")
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="context", status="failed", message=str(exc)
                )
            )
            return IntelligenceRunResult(
                scan_result=scan_result,
                platform_result=None,
                memory_merge_result=None,
                specialist_result=specialist_result,
                governance_result=governance_result,
                review_result=review_result,
                scan_id=effective_scan_id,
                profile=self.profile,
                diagnostics=diagnostics,
                errors=errors,
            )

        # ── Step 4: Gen1 analyze + memory merge ──────────────────────────────
        t3 = datetime.now(UTC)
        try:
            from venruk.intelligence.memory.memory import RepositoryMemory
            from venruk.intelligence.platform.platform import (
                EngineeringIntelligencePlatform,
            )
            from venruk.intelligence.platform.platform_models import PlatformConfig

            repo_id = scan_result.project_name if scan_result else self.project_root.name
            memory = RepositoryMemory(repo_id=repo_id)
            platform = EngineeringIntelligencePlatform(
                context=ctx,
                memory=memory,
                config=PlatformConfig(
                    repo_id=repo_id,
                    scan_id=effective_scan_id,
                ),
            )
            platform_result = platform.analyze()

            memory_merge_result = memory.merge_scan(
                scan_id=effective_scan_id,
                knowledge_context=platform_result.knowledge_context,
                dna=platform_result.repository_dna,
                reasoning_result=platform_result if platform_result.decisions else None,
                correlation_result=platform_result if platform_result.initiatives else None,
            )

            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="gen1_analyze",
                    status="ok",
                    message="Platform analyze + memory merge complete",
                    duration_ms=_elapsed_ms(t3),
                )
            )
        except Exception as exc:
            errors.append(f"Gen1 analyze failed: {exc}")
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="gen1_analyze", status="failed", message=str(exc)
                )
            )
            return IntelligenceRunResult(
                scan_result=scan_result,
                platform_result=platform_result,
                memory_merge_result=memory_merge_result,
                specialist_result=specialist_result,
                governance_result=governance_result,
                review_result=review_result,
                scan_id=effective_scan_id,
                profile=self.profile,
                diagnostics=diagnostics,
                errors=errors,
            )

        # ── Step 5: Gen2 fleet notify (Team+) ────────────────────────────────
        if self.profile.enables_gen2:
            t4 = datetime.now(UTC)
            try:
                fabric = self._get_fabric()
                if fabric is not None:
                    fabric.notify_scan_complete(
                        repo_id=repo_id,
                        scan_id=effective_scan_id,
                        memory=memory,
                    )
                    diagnostics.append(
                        OrchestratorStepDiagnostic(
                            step="gen2_fleet",
                            status="ok",
                            message="Fleet notified",
                            duration_ms=_elapsed_ms(t4),
                        )
                    )
                else:
                    warnings.append(
                        "Gen2 enabled but no fleet registry configured. "
                        "Run `venruk fleet register` to register this repo."
                    )
                    diagnostics.append(
                        OrchestratorStepDiagnostic(
                            step="gen2_fleet",
                            status="skipped",
                            message="No fleet registry",
                        )
                    )
            except Exception as exc:
                warnings.append(f"Gen2 notify failed: {exc}")
                diagnostics.append(
                    OrchestratorStepDiagnostic(
                        step="gen2_fleet", status="failed", message=str(exc)
                    )
                )
        else:
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="gen2_fleet",
                    status="skipped",
                    message=f"Profile '{self.profile.value}' does not enable Gen2",
                )
            )

        # ── Step 6: Gen3 snapshot (Organization+) ────────────────────────────
        if self.profile.enables_gen3 and self.config.deployment.enable_scheduled_snapshots:
            t5 = datetime.now(UTC)
            try:
                learning = self._get_learning()
                fabric = self._get_fabric()
                if learning is not None and fabric is not None:
                    org_id = self.config.deployment.organization_id or "default"
                    learning.snapshot_now(fabric, organization_id=org_id)
                    if governance_result is not None:
                        from venruk.governance.bridge import record_governed_to_learning

                        recorded = record_governed_to_learning(
                            governance_result,
                            learning,
                            organization_id=org_id,
                        )
                    elif specialist_result is not None:
                        from venruk.specialists.bridge import (
                            record_recommendations_to_learning,
                        )

                        recorded = record_recommendations_to_learning(
                            specialist_result,
                            learning,
                            organization_id=org_id,
                        )
                    else:
                        recorded = 0
                    if recorded:
                        diagnostics.append(
                            OrchestratorStepDiagnostic(
                                step="gen3_outcomes",
                                status="ok",
                                message=f"Recorded {recorded} governed outcomes",
                                duration_ms=0.0,
                            )
                        )
                    diagnostics.append(
                        OrchestratorStepDiagnostic(
                            step="gen3_snapshot",
                            status="ok",
                            message=f"Snapshot recorded for org {org_id}",
                            duration_ms=_elapsed_ms(t5),
                        )
                    )
                else:
                    diagnostics.append(
                        OrchestratorStepDiagnostic(
                            step="gen3_snapshot",
                            status="skipped",
                            message="Learning fabric or fleet not configured",
                        )
                    )
            except Exception as exc:
                warnings.append(f"Gen3 snapshot failed: {exc}")
                diagnostics.append(
                    OrchestratorStepDiagnostic(
                        step="gen3_snapshot", status="failed", message=str(exc)
                    )
                )
        elif self.profile.enables_gen3:
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="gen3_snapshot",
                    status="skipped",
                    message="enable_scheduled_snapshots=false in deployment config",
                )
            )
        else:
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="gen3_snapshot",
                    status="skipped",
                    message=f"Profile '{self.profile.value}' does not enable Gen3",
                )
            )

        return IntelligenceRunResult(
            scan_result=scan_result,
            platform_result=platform_result,
            memory_merge_result=memory_merge_result,
            specialist_result=specialist_result,
            governance_result=governance_result,
            review_result=review_result,
            scan_id=effective_scan_id,
            profile=self.profile,
            diagnostics=diagnostics,
            errors=errors,
            warnings=warnings,
        )

    def analyze_incremental(
        self,
        *,
        scan_id: str | None = None,
        persist: bool = False,
    ) -> IntelligenceRunResult:
        """
        Re-run Gen1–Gen3 on persisted scan data without re-scanning (P6-3).

        Used by fleet analyze jobs when scan artifacts already exist in the store.
        """
        return self.run(scan=False, scan_id=scan_id, persist=persist)

    def resolve_fabric(self) -> Any | None:
        """Public API: load Gen2 fabric when profile enables org context (W-E3)."""
        if not self.profile.enables_gen2:
            return None
        return self._get_fabric()

    def _get_fabric(self) -> Any | None:
        if self._fabric is not None:
            return self._fabric
        registry_path = self.config.deployment.fleet_registry_path
        if registry_path is None:
            default = self.project_root / ".venruk" / "fleet-registry.json"
            if not default.exists():
                return None
            registry_path = str(default)
        try:
            from venruk.fabric.fabric import EngineeringIntelligenceFabric
            from venruk.fleet.persistence import load_fleet_registry

            self._fabric = load_fleet_registry(Path(registry_path))
            return self._fabric
        except Exception:
            return None

    def _get_learning(self) -> Any | None:
        if self._learning is not None:
            return self._learning
        try:
            from venruk.learning.fabric import LearningFabric

            self._learning = LearningFabric()
            return self._learning
        except Exception:
            return None


def _elapsed_ms(start: datetime) -> float:
    return (datetime.now(UTC) - start).total_seconds() * 1000


def _run_specialist_step(
    scan_result: ScanResult | None,
    *,
    repo_id: str,
    root_path: str,
) -> tuple[Any | None, list[OrchestratorStepDiagnostic]]:
    """Run specialist pipeline on scan findings (composition layer)."""
    diagnostics: list[OrchestratorStepDiagnostic] = []
    t_spec = datetime.now(UTC)
    try:
        from venruk.specialists.pipeline import SpecialistAnalysisPipeline

        if scan_result is not None and scan_result.findings:
            result = SpecialistAnalysisPipeline().run(
                scan_result,
                repo_id=repo_id,
                root_path=root_path,
            )
            rec_count = 0
            if result.payload is not None:
                rec_count = getattr(result.payload, "recommendation_count", 0)
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="specialist",
                    status="ok",
                    message=f"Specialist analysis: {rec_count} recommendations",
                    duration_ms=_elapsed_ms(t_spec),
                )
            )
            return result, diagnostics

        diagnostics.append(
            OrchestratorStepDiagnostic(
                step="specialist",
                status="skipped",
                message="No findings for specialist analysis",
            )
        )
        return None, diagnostics
    except Exception as exc:
        diagnostics.append(
            OrchestratorStepDiagnostic(
                step="specialist",
                status="failed",
                message=str(exc),
                duration_ms=_elapsed_ms(t_spec),
            )
        )
        return None, diagnostics


def _run_governance_step(
    specialist_result: Any | None,
) -> tuple[Any | None, list[OrchestratorStepDiagnostic]]:
    """Run governance pipeline on specialist recommendations."""
    diagnostics: list[OrchestratorStepDiagnostic] = []
    t_gov = datetime.now(UTC)
    try:
        from venruk.governance.pipeline import GovernancePipeline

        if specialist_result is None or specialist_result.payload is None:
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="governance",
                    status="skipped",
                    message="No specialist results for governance",
                )
            )
            return None, diagnostics

        result = GovernancePipeline().run(specialist_result)
        rec_count = getattr(result.payload, "recommendation_count", 0)
        blocked = getattr(result.payload, "blocked_count", 0)
        diagnostics.append(
            OrchestratorStepDiagnostic(
                step="governance",
                status="ok",
                message=f"Governance: {rec_count} recommendations ({blocked} blocked)",
                duration_ms=_elapsed_ms(t_gov),
            )
        )
        return result, diagnostics
    except Exception as exc:
        diagnostics.append(
            OrchestratorStepDiagnostic(
                step="governance",
                status="failed",
                message=str(exc),
                duration_ms=_elapsed_ms(t_gov),
            )
        )
        return None, diagnostics


def _run_review_step(
    scan_result: ScanResult | None,
    governance_result: Any | None,
    *,
    repo_id: str,
) -> tuple[Any | None, list[OrchestratorStepDiagnostic]]:
    """Run review engine on governed intelligence (composition layer)."""
    diagnostics: list[OrchestratorStepDiagnostic] = []
    t_rev = datetime.now(UTC)
    try:
        from venruk.workflow.engine import ReviewEngine

        if scan_result is None or governance_result is None:
            diagnostics.append(
                OrchestratorStepDiagnostic(
                    step="review",
                    status="skipped",
                    message="No scan or governance results for review",
                )
            )
            return None, diagnostics

        review = ReviewEngine().create_review(
            scan_result,
            governance_result,
            repo_id=repo_id,
        )
        diagnostics.append(
            OrchestratorStepDiagnostic(
                step="review",
                status="ok",
                message=(
                    f"Review {review.review_id}: "
                    f"{len(review.recommendations)} recommendations, "
                    f"status={review.status.value}"
                ),
                duration_ms=_elapsed_ms(t_rev),
            )
        )
        return review, diagnostics
    except Exception as exc:
        diagnostics.append(
            OrchestratorStepDiagnostic(
                step="review",
                status="failed",
                message=str(exc),
                duration_ms=_elapsed_ms(t_rev),
            )
        )
        return None, diagnostics


def _git_info(root: Path) -> tuple[str | None, str | None]:
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        branch = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        c = commit.stdout.strip() if commit.returncode == 0 else None
        b = branch.stdout.strip() if branch.returncode == 0 else None
        return c, b
    except Exception:
        return None, None
