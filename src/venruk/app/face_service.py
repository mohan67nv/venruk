"""Face pipeline — canonical snapshot → workspace → intelligence → projections → report."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from venruk.app.core_coordinator import get_platform_core_coordinator
from venruk.contracts.event_log import ScanEventLog
from venruk.contracts.events import FaceEvent, FaceEventType
from venruk.contracts.lifecycle import on_snapshot_persisted
from venruk.contracts.scan_report.exporter import export_scan_report
from venruk.contracts.scan_report.v1 import ReportProfile, ScanReport
from venruk.contracts.snapshot import IntelligenceSnapshot, SnapshotStore
from venruk.contracts.trend_store import TrendStore
from venruk.core.config import load_config
from venruk.core.models import ScanMode
from venruk.reasoning.result import ReasoningResult
from venruk.intelligence.services.bundle import IntelligenceBundle
from venruk.intelligence.trends import derive_trends
from venruk.platform.composition import (
    FACE_MODE_IDS,
    PERSONA_ONLY_VIEW_KINDS,
    StaticModeComposition,
    WorkspaceContext,
)
from venruk.platform.tier_gate import TenantConfig, Tier, TierFeatureGate
from venruk.platform.realtime_bridge import (
    publish_projection_rebuilt,
    publish_scan_completed_and_materialize,
    publish_snapshot_persisted,
)
from venruk.projections.builder import Density, ProjectionBuilder
from venruk.projections.cache import ReadModelCache, get_read_model_cache
from venruk.projections.models import ViewKind
from venruk.projections.personas import PersonaKind, resolve_persona
from venruk.store.residency import org_policy_for_tenant, resolve_data_residency
from venruk.store.tiers import StorageTier, TieredFilesystemSnapshotProvider
from venruk.workspace.diff import DiffEngine, DiffResult, WorkspaceDiff, derive_changed_paths
from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class FaceBundle:
    """Complete Face pipeline output — internal composition seam."""

    snapshot: IntelligenceSnapshot
    workspace: EngineeringWorkspace
    intelligence: IntelligenceBundle
    reasoning: ReasoningResult
    report: ScanReport
    diff: DiffResult | None = None


class FaceService:
    """
    Production Face composition — implements Architecture Freeze v3 pipeline.

    Compute plane is frozen; this service only integrates outputs.
    """

    def __init__(
        self,
        *,
        workspace_service: Any | None = None,
        projection_builder: ProjectionBuilder | None = None,
        read_model_cache: ReadModelCache | None = None,
    ) -> None:
        self._workspace_service = workspace_service
        self._projection_builder = projection_builder or ProjectionBuilder()
        self._cache = read_model_cache or get_read_model_cache()
        self._core = get_platform_core_coordinator()

    def _publish_face(self, event: FaceEvent) -> None:
        self._core.publish_face_event(event)

    def _get_workspace_service(self) -> Any:
        if self._workspace_service is None:
            from venruk.app.workspace_service import WorkspaceService

            self._workspace_service = WorkspaceService()
        return self._workspace_service

    def build(
        self,
        project_root: Path | str,
        *,
        persist: bool = False,
        scan_mode: ScanMode = ScanMode.QUICK,
        report_profile: ReportProfile = ReportProfile.DEVELOPER,
        persona: PersonaKind | str | None = None,
    ) -> FaceBundle:
        root = Path(project_root).resolve()
        if persona is not None:
            _, report_profile = resolve_persona(persona)

        workspace = self._get_workspace_service().build(
            root,
            persist=persist,
            notify_runtime=True,
            via_orchestrator=True,
            scan_mode=scan_mode,
        )
        tenant_id = "default"
        try:
            tenant_id = load_config(root).deployment.organization_id or "default"
        except Exception:
            pass

        snapshot_store = SnapshotStore(root)
        previous = snapshot_store.load_latest()
        trend_metadata = derive_trends(root)
        data_residency = resolve_data_residency(root, tenant_id)

        snapshot = IntelligenceSnapshot.from_workspace(
            workspace,
            tenant_id=tenant_id,
            trend_metadata=trend_metadata,
            parent_snapshot_id=previous.snapshot_id if previous else None,
            changed_paths=derive_changed_paths(previous, workspace),
            data_residency=data_residency,
        )
        ws_diff = DiffEngine.compute(previous, snapshot)

        if persist:
            org_policy = org_policy_for_tenant(tenant_id, data_residency)
            TieredFilesystemSnapshotProvider(root).write_snapshot(
                snapshot,
                StorageTier.HOT,
                org_policy=org_policy,
            )
            on_snapshot_persisted(root, snapshot)
            publish_snapshot_persisted(snapshot)
            self._publish_face(
                FaceEvent(
                    event_type=FaceEventType.SNAPSHOT_PERSISTED,
                    snapshot_id=snapshot.snapshot_id,
                    tenant_id=tenant_id,
                    repo_id=snapshot.repo_id,
                    scan_id=snapshot.scan_id,
                    payload={"content_hash": snapshot.content_hash},
                )
            )

        workspace = EngineeringWorkspace(
            workspace_id=workspace.workspace_id,
            repo_id=workspace.repo_id,
            scan_id=workspace.scan_id,
            snapshot_id=snapshot.snapshot_id,
            review=workspace.review,
            findings=workspace.findings,
            policy_results=workspace.policy_results,
            recommendations=workspace.recommendations,
            repository_summary=workspace.repository_summary,
            health=workspace.health,
            portfolio=workspace.portfolio,
            fleet=workspace.fleet,
            learning=workspace.learning,
            copilot_context=workspace.copilot_context,
            runtime_status=workspace.runtime_status,
            platform_version=workspace.platform_version,
            provenance=workspace.provenance,
            confidence=workspace.confidence,
            lifecycle=workspace.lifecycle,
            scope=workspace.scope,
            content_hash=workspace.content_hash,
            produced_at=workspace.produced_at,
        )

        trend_series = TrendStore(root).all_series()
        intelligence = get_platform_core_coordinator().derive_intelligence(
            workspace, project_root=root, trend_series=trend_series
        )
        reasoning = get_platform_core_coordinator().reason(workspace, intelligence)
        self._publish_face(
            FaceEvent(
                event_type=FaceEventType.INTELLIGENCE_DERIVED,
                snapshot_id=snapshot.snapshot_id,
                tenant_id=tenant_id,
                repo_id=snapshot.repo_id,
                scan_id=snapshot.scan_id,
            )
        )

        report = export_scan_report(snapshot, workspace, intelligence, profile=report_profile)

        for view in self._projection_builder.build_all(workspace, intelligence):
            self._cache.put(
                snapshot.snapshot_id,
                view.kind,
                view.to_dict(),
                density=view.density,
                tenant_id=tenant_id,
            )
            self._publish_face(
                FaceEvent(
                    event_type=FaceEventType.PROJECTION_BUILT,
                    snapshot_id=snapshot.snapshot_id,
                    tenant_id=tenant_id,
                    repo_id=snapshot.repo_id,
                    scan_id=snapshot.scan_id,
                    payload={"view_kind": view.kind.value},
                )
            )
            publish_projection_rebuilt(snapshot=snapshot, view_kind=view.kind.value)

        if persist:
            publish_scan_completed_and_materialize(root, snapshot)

        return FaceBundle(
            snapshot=snapshot,
            workspace=workspace,
            intelligence=intelligence,
            reasoning=reasoning,
            report=report,
            diff=ws_diff,
        )

    def render_persona(
        self,
        workspace: EngineeringWorkspace,
        persona: PersonaKind | str,
        *,
        intelligence: IntelligenceBundle | None = None,
        density: Density = Density.STANDARD,
    ) -> dict[str, Any]:
        view_kind, _ = resolve_persona(persona)
        return self.render_view(workspace, view_kind, intelligence=intelligence, density=density)

    def render_view(
        self,
        workspace: EngineeringWorkspace,
        kind: ViewKind | str,
        *,
        intelligence: IntelligenceBundle | None = None,
        density: Density = Density.STANDARD,
        use_cache: bool = True,
        tenant_id: str = "default",
    ) -> dict[str, Any]:
        """Return derived View DTO dict — never reads workspace.widgets."""
        view, _ = self.render_view_with_cache_status(
            workspace,
            kind,
            intelligence=intelligence,
            density=density,
            use_cache=use_cache,
            tenant_id=tenant_id,
        )
        return view

    def render_view_with_cache_status(
        self,
        workspace: EngineeringWorkspace,
        kind: ViewKind | str,
        *,
        intelligence: IntelligenceBundle | None = None,
        density: Density = Density.STANDARD,
        use_cache: bool = True,
        tenant_id: str = "default",
        tenant_config: TenantConfig | None = None,
        project_root: Path | None = None,
    ) -> tuple[dict[str, Any], bool]:
        """Return derived View DTO and whether the read-model cache was hit.

        Y31: composition strategy is resolved through TierFeatureGate, not hardcoded.
        Community/Free/Pro/Team → StaticModeComposition (unchanged Face behaviour).
        Business/Enterprise      → AdaptiveCompositionEngine (2031 experience layer).
        """
        target = kind if isinstance(kind, ViewKind) else ViewKind(kind)
        sid = workspace.snapshot_id or workspace.workspace_id
        if use_cache:
            cached = self._cache.get(sid, target, density=density.value, tenant_id=tenant_id)
            if cached is not None:
                return cached, True

        intel = intelligence or get_platform_core_coordinator().derive_intelligence(workspace)
        if target in PERSONA_ONLY_VIEW_KINDS or target.value not in FACE_MODE_IDS:
            view = self._projection_builder.build(
                workspace,
                intel,
                target,
                density=density,
                project_root=project_root,
            )
        else:
            config = tenant_config or TenantConfig(tenant_id=tenant_id)
            composition = TierFeatureGate().get_composition_strategy(config)
            ctx = WorkspaceContext(
                mode_id=target.value,
                workspace=workspace,
                intelligence=intel,
                density=density,
                project_root=project_root,
            )
            import time

            from venruk.platform.observability import record_compose_duration
            from venruk.platform.tier_gate import TierFeatureGate as _TierFeatureGate

            strategy = "adaptive" if _TierFeatureGate().is_adaptive_composition(config) else "static"
            t0 = time.monotonic()
            view = composition.compose_view(ctx)
            record_compose_duration(
                (time.monotonic() - t0) * 1000,
                strategy=strategy,
                intent_kind=target.value,
            )
        payload = view.to_dict()
        self._cache.put(sid, target, payload, density=density.value, tenant_id=tenant_id)
        return payload, False

    def render_pr_comment(
        self,
        bundle: FaceBundle,
        *,
        diff: DiffResult | None = None,
        workspace_url: str | None = None,
    ) -> str:
        """PR markdown — DiffEngine delta + top-3 decisions."""
        from venruk.workflow.scan_report import build_pr_surface

        view = self.render_persona(bundle.workspace, PersonaKind.PR, intelligence=bundle.intelligence)
        return build_pr_surface(
            bundle.report,
            diff=diff or bundle.diff,
            view=view,
            workspace_url=workspace_url,
        )

    def export_report(
        self,
        bundle: FaceBundle,
        *,
        profile: ReportProfile | None = None,
    ) -> ScanReport:
        prof = profile or bundle.report.profile
        if prof == bundle.report.profile:
            return bundle.report
        return export_scan_report(
            bundle.snapshot,
            bundle.workspace,
            bundle.intelligence,
            profile=prof,
        )

    def list_views(self, workspace: EngineeringWorkspace) -> tuple[dict[str, Any], ...]:
        intel = get_platform_core_coordinator().derive_intelligence(workspace)
        return tuple(v.to_dict() for v in self._projection_builder.build_all(workspace, intel))
