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
from venruk.product.knowledge.models import Blueprint, KnowledgeObject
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
        return self._store.coverage()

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
