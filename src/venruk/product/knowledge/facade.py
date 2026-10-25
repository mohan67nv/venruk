"""KnowledgePublishingService — EKPP product facade (K1).

Pattern: ``product/execution/facade.py`` (PC-06). Consumes VPAS through
``PlatformCoreCoordinator`` delegation seams only:

  * ENG-0003 WorkspaceService  → workspace binding
  * ENG-0100 derive_intelligence → IntelligenceBundle
  * ENG-0005 snapshot pinning  → object traceability

Reuses Program 12 Engineering Session for publish runs (§17) — opens a
session with trigger ``knowledge.generate`` and closes with ``improvement``.

Feature flag: ``product.knowledge`` (whole program, §22).
"""
from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.product.knowledge.knowledge_objects import KnowledgeObjectGenerator
from venruk.product.knowledge.blueprint_engine import BlueprintEngine
from venruk.product.knowledge.models import (
    Blueprint,
    EngineeringPassport,
    EngineeringReport,
    KnowledgeObject,
    PublicationManifest,
)
from venruk.product.knowledge.passport import PassportService
from venruk.product.knowledge.publishing import PublishingRuntime
from venruk.product.knowledge.reports import ReportGenerators
from venruk.product.knowledge.coverage import KnowledgeCoverageDashboard
from venruk.product.knowledge.packs import ExtendedPackRuntime, PackResult
from venruk.product.knowledge.sync import DocumentationSync, SyncResult
from venruk.product.knowledge.store import KnowledgeRepository

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.workspace.models import EngineeringWorkspace


class KnowledgePublishingService:
    """EKPP product facade (feature flag: product.knowledge)."""

    PRODUCT_ID = "PC-07"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._root = Path(project_root or ".").resolve()
        self._store = KnowledgeRepository(self._root)
        self._generator = KnowledgeObjectGenerator()
        self._blueprints = BlueprintEngine()
        self._reports = ReportGenerators(project_root=self._root)
        self._passport = PassportService(project_root=self._root)
        self._publisher = PublishingRuntime(project_root=self._root)
        self._sync = DocumentationSync(
            self._store,
            self._generator,
            project_root=self._root,
            derive_intelligence=self._core.derive_intelligence,
        )
        self._packs = ExtendedPackRuntime(
            self._store,
            project_root=self._root,
            generate_objects=self.generate_objects,
            get_passport=self.get_passport,
            generate_blueprint=self.generate_blueprint,
            generate_report=self.generate_report,
            publish=self.publish,
        )
        self._coverage = KnowledgeCoverageDashboard(self._store, project_root=self._root)

    def generate_objects(
        self,
        workspace: EngineeringWorkspace,
        *,
        persist: bool = True,
        record_session: bool = True,
    ) -> list[KnowledgeObject]:
        """Derive intelligence and emit versioned Knowledge Objects."""
        intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        raw = self._generator.generate(workspace, intelligence)
        if not persist:
            return raw

        saved: list[KnowledgeObject] = []
        for obj in raw:
            stored, _ = self._store.upsert_fresh(obj)
            saved.append(stored)

        if record_session:
            self._record_publish_session(workspace, saved)

        return saved

    def list_objects(
        self,
        *,
        type: str | None = None,
        snapshot_id: str | None = None,
        include_stale: bool = False,
    ) -> list[KnowledgeObject]:
        return self._store.query(
            type=type,
            snapshot_id=snapshot_id,
            include_stale=include_stale,
        )

    def get_object(self, object_id: str) -> KnowledgeObject | None:
        return self._store.get(object_id)

    def coverage(self) -> dict[str, Any]:
        return self._coverage.metrics()

    def coverage_dashboard(self) -> dict[str, Any]:
        """Full program coverage metrics (K7)."""
        return self._coverage.metrics()

    def onboard(self, workspace: EngineeringWorkspace) -> PackResult:
        """Run onboarding pack — passport + blueprint + report + publish (K7)."""
        return self._packs.run_onboarding(workspace)

    def due_diligence(self, workspace: EngineeringWorkspace) -> PackResult:
        """Run investor due-diligence pack (K7, flag-gated)."""
        return self._packs.run_due_diligence(workspace)

    def compliance_package(self, workspace: EngineeringWorkspace) -> PackResult:
        """Generate ENG-0806 compliance evidence in knowledge repository (K7)."""
        return self._packs.run_compliance_package(workspace)

    def generate_blueprint(
        self,
        workspace: EngineeringWorkspace,
        kind: str,
        *,
        ensure_objects: bool = True,
    ) -> Blueprint:
        """Compose and publish a blueprint from Knowledge Objects (K2)."""
        if ensure_objects:
            self.generate_objects(workspace, record_session=False)
        objects = self.list_objects(
            snapshot_id=workspace.snapshot_id,
            include_stale=False,
        )
        blueprint = self._blueprints.compose(
            kind,
            objects,
            source_snapshot_id=workspace.snapshot_id,
        )
        return self._store.publish_blueprint(blueprint)

    def get_blueprint(self, blueprint_id: str) -> Blueprint | None:
        return self._store.get_blueprint(blueprint_id)

    def list_blueprints(self, *, kind: str | None = None) -> list[Blueprint]:
        return self._store.list_blueprints(kind=kind)

    def generate_report(
        self,
        workspace: EngineeringWorkspace,
        kind: str,
        *,
        audience: str | None = None,
        ensure_objects: bool = True,
    ) -> EngineeringReport:
        """Generate and publish an engineering report (K3)."""
        from venruk.product.feature_flags import is_product_enabled

        if kind == "due_diligence" and not is_product_enabled("product.knowledge.due_diligence"):
            raise ValueError("product.knowledge.due_diligence is disabled")
        intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        if ensure_objects:
            self.generate_objects(workspace, record_session=False)
        objects = self.list_objects(snapshot_id=workspace.snapshot_id, include_stale=False)
        report = self._reports.generate(
            kind,
            workspace,
            intelligence,
            objects,
            audience=audience,
        )
        return self._store.publish_report(report)

    def get_report(self, report_id: str) -> EngineeringReport | None:
        return self._store.get_report(report_id)

    def list_reports(self, *, kind: str | None = None) -> list[EngineeringReport]:
        return self._store.list_reports(kind=kind)

    def get_passport(
        self,
        workspace: EngineeringWorkspace,
        *,
        refresh: bool = True,
        ensure_objects: bool = True,
    ) -> EngineeringPassport:
        """Assemble or fetch the living Engineering Passport (K4)."""
        if not refresh:
            existing = self._store.get_passport(workspace.repo_id)
            if existing is not None:
                return existing
        intelligence = self._core.derive_intelligence(workspace, project_root=self._root)
        if ensure_objects:
            self.generate_objects(workspace, record_session=False)
        objects = self.list_objects(snapshot_id=workspace.snapshot_id, include_stale=False)
        passport = self._passport.assemble(workspace, intelligence, objects)
        return self._store.publish_passport(passport)

    def publish(
        self,
        *,
        artifact_kind: str,
        artifact_id: str,
        targets: tuple[str, ...] | None = None,
        publisher: str = "api",
        workspace: EngineeringWorkspace | None = None,
    ) -> PublicationManifest:
        """Publish artifact to resolved targets via ENG-0406 export (K5)."""
        payload, repo_id, snapshot_id, scan_id = self._load_artifact(
            artifact_kind, artifact_id, workspace=workspace
        )
        manifest = self._publisher.publish(
            artifact_kind=artifact_kind,
            artifact_id=artifact_id,
            payload=payload,
            repo_id=repo_id,
            snapshot_id=snapshot_id,
            targets=targets,
            publisher=publisher,
            scan_id=scan_id,
        )
        return self._store.publish_manifest(manifest)

    def get_manifest(self, manifest_id: str) -> PublicationManifest | None:
        return self._store.get_manifest(manifest_id)

    def list_manifests(
        self, *, artifact_id: str | None = None, artifact_kind: str | None = None
    ) -> list[PublicationManifest]:
        return self._store.list_manifests(
            artifact_id=artifact_id, artifact_kind=artifact_kind
        )

    def sync_documentation(
        self,
        workspace: EngineeringWorkspace,
        *,
        force: bool = False,
    ) -> SyncResult:
        """Living documentation sync — refreshes stale objects only (K6)."""
        from venruk.product.feature_flags import is_product_enabled

        if is_product_enabled("product.knowledge.sync"):
            self._sync.register_subscribers()
        return self._sync.sync(workspace, force=force)

    def schedule_documentation_sync(
        self,
        workspace: EngineeringWorkspace,
        *,
        cron_expr: str = "0 6 * * *",
    ) -> SyncResult:
        return self._sync.schedule_sync(workspace, cron_expr=cron_expr)

    def register_sync_subscribers(self) -> None:
        """Wire event subscribers when product.knowledge.sync is enabled."""
        from venruk.product.feature_flags import is_product_enabled

        if is_product_enabled("product.knowledge.sync"):
            self._sync.register_subscribers()

    def _load_artifact(
        self,
        artifact_kind: str,
        artifact_id: str,
        *,
        workspace: EngineeringWorkspace | None = None,
    ) -> tuple[dict[str, Any], str, str, str]:
        if artifact_kind == "blueprint":
            bp = self._store.get_blueprint(artifact_id)
            if bp is None:
                raise KeyError(f"Unknown blueprint: {artifact_id}")
            repo_id = workspace.repo_id if workspace else "repository"
            return bp.to_dict(), repo_id, bp.source_snapshot_id, ""
        if artifact_kind == "report":
            rpt = self._store.get_report(artifact_id)
            if rpt is None:
                raise KeyError(f"Unknown report: {artifact_id}")
            repo_id = str(rpt.metrics.get("repo_id", workspace.repo_id if workspace else artifact_id))
            return rpt.to_dict(), repo_id, rpt.source_snapshot_id, ""
        if artifact_kind == "passport":
            pp = self._store.get_passport(artifact_id)
            if pp is None:
                raise KeyError(f"Unknown passport for repo: {artifact_id}")
            return pp.to_dict(), pp.repo_id, pp.source_snapshot_id, str(pp.identity.get("scan_id", ""))
        raise ValueError(f"Unknown artifact kind: {artifact_kind}")

    def _record_publish_session(
        self,
        workspace: EngineeringWorkspace,
        objects: list[KnowledgeObject],
    ) -> None:
        """Soft coupling to Program 12 — session close feeds Program 14 learning."""
        try:
            from venruk.product.execution import get_execution_service

            service = get_execution_service(project_root=self._root)
            session = service.open_session(
                repository=workspace.repo_id,
                trigger="knowledge.generate",
                workspace=workspace,
            )
            service.close_session(
                session.session_id,
                final_outcome="improvement",
                confidence_predicted=1.0,
                confidence_actual=1.0,
                patch_id=objects[0].object_id if objects else "",
            )
        except Exception:
            pass

    @property
    def repository(self) -> KnowledgeRepository:
        return self._store

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_service: KnowledgePublishingService | None = None


def get_knowledge_service(
    *, project_root: Path | str | None = None
) -> KnowledgePublishingService:
    global _service
    if _service is None or project_root is not None:
        _service = KnowledgePublishingService(project_root=project_root)
    return _service


def reset_knowledge_service() -> None:
    global _service
    _service = None
