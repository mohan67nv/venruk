"""Extended knowledge packs (K7) — onboarding, due-diligence, compliance.

Orchestrates existing EKPP primitives; no duplicate generators (program §10).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

from venruk.product.feature_flags import is_product_enabled

if TYPE_CHECKING:
    from venruk.product.knowledge.models import Blueprint, EngineeringPassport, EngineeringReport, PublicationManifest
    from venruk.workspace.models import EngineeringWorkspace

ONBOARDING_STEPS: tuple[str, ...] = (
    "generate_objects",
    "passport",
    "architecture_blueprint",
    "engineering_report",
    "publish_artifacts",
)


@dataclass(frozen=True)
class PackResult:
    """Outcome of an extended pack run."""

    pack_kind: str
    steps_completed: tuple[str, ...]
    artifact_ids: dict[str, str] = field(default_factory=dict)
    manifest_ids: tuple[str, ...] = ()
    compliance_path: str = ""
    message: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "pack_kind": self.pack_kind,
            "steps_completed": list(self.steps_completed),
            "artifact_ids": dict(self.artifact_ids),
            "manifest_ids": list(self.manifest_ids),
            "compliance_path": self.compliance_path,
            "message": self.message,
        }


class ExtendedPackRuntime:
    """K7 pack orchestration over KnowledgePublishingService seams."""

    def __init__(
        self,
        store: Any,
        *,
        project_root: Path | str,
        generate_objects: Callable[..., Any],
        get_passport: Callable[..., EngineeringPassport],
        generate_blueprint: Callable[..., Blueprint],
        generate_report: Callable[..., EngineeringReport],
        publish: Callable[..., PublicationManifest],
    ) -> None:
        self._store = store
        self._root = Path(project_root).resolve()
        self._generate_objects = generate_objects
        self._get_passport = get_passport
        self._generate_blueprint = generate_blueprint
        self._generate_report = generate_report
        self._publish = publish

    def run_onboarding(self, workspace: EngineeringWorkspace) -> PackResult:
        """``venruk onboard`` — passport + architecture blueprint + engineering report."""
        steps: list[str] = []
        artifacts: dict[str, str] = {}
        manifests: list[str] = []

        self._generate_objects(workspace, record_session=False)
        steps.append("generate_objects")

        passport = self._get_passport(workspace)
        artifacts["passport"] = passport.repo_id
        steps.append("passport")

        blueprint = self._generate_blueprint(workspace, "architecture", ensure_objects=False)
        artifacts["blueprint"] = blueprint.blueprint_id
        steps.append("architecture_blueprint")

        report = self._generate_report(workspace, "engineering", ensure_objects=False)
        artifacts["report"] = report.report_id
        steps.append("engineering_report")

        for kind, aid in (
            ("passport", passport.repo_id),
            ("blueprint", blueprint.blueprint_id),
            ("report", report.report_id),
        ):
            manifest = self._publish(
                artifact_kind=kind,
                artifact_id=aid,
                workspace=workspace,
                publisher="onboarding",
            )
            manifests.append(manifest.manifest_id)
        steps.append("publish_artifacts")

        self._record_onboarding_session(workspace, artifacts)
        return PackResult(
            pack_kind="onboarding",
            steps_completed=tuple(steps),
            artifact_ids=artifacts,
            manifest_ids=tuple(manifests),
            message="Onboarding pack complete",
        )

    def run_due_diligence(self, workspace: EngineeringWorkspace) -> PackResult:
        """Investor due-diligence pack — gated by product.knowledge.due_diligence."""
        if not is_product_enabled("product.knowledge.due_diligence"):
            raise ValueError("product.knowledge.due_diligence is disabled")

        steps: list[str] = ["generate_objects"]
        self._generate_objects(workspace, record_session=False)

        report = self._generate_report(workspace, "due_diligence", ensure_objects=False)
        steps.append("due_diligence_report")

        compliance_path = self._export_compliance(workspace)
        steps.append("compliance_package")

        manifest = self._publish(
            artifact_kind="report",
            artifact_id=report.report_id,
            workspace=workspace,
            publisher="due_diligence",
            targets=("markdown", "html"),
        )
        steps.append("publish_report")

        return PackResult(
            pack_kind="due_diligence",
            steps_completed=tuple(steps),
            artifact_ids={"report": report.report_id},
            manifest_ids=(manifest.manifest_id,),
            compliance_path=compliance_path,
            message="Due diligence pack complete",
        )

    def run_compliance_package(self, workspace: EngineeringWorkspace) -> PackResult:
        """ENG-0806 compliance evidence bundle linked to knowledge repository."""
        path = self._export_compliance(workspace)
        self._store.emit_event(
            "knowledge.compliance.packaged",
            {"repo_id": workspace.repo_id, "path": path},
        )
        return PackResult(
            pack_kind="compliance",
            steps_completed=("compliance_package",),
            compliance_path=path,
            message="Compliance evidence package generated",
        )

    def _export_compliance(self, workspace: EngineeringWorkspace) -> str:
        from venruk.compliance.reporter import ComplianceReporter

        reporter = ComplianceReporter()
        audit_path = self._root / ".venruk" / "store" / "copilot_audit.jsonl"
        package = reporter.generate(
            list(workspace.findings),
            scan_id=workspace.scan_id,
            audit_log_path=audit_path if audit_path.exists() else None,
        )
        out_dir = self._root / ".venruk" / "knowledge" / "compliance"
        out_path = out_dir / f"{workspace.scan_id or workspace.repo_id}.json"
        reporter.export_json(package, out_path)
        return str(out_path.relative_to(self._root))

    def _record_onboarding_session(
        self, workspace: EngineeringWorkspace, artifacts: dict[str, str]
    ) -> None:
        try:
            from venruk.product.execution import get_execution_service

            service = get_execution_service(project_root=self._root)
            session = service.open_session(
                repository=workspace.repo_id,
                trigger="onboarding",
                workspace=workspace,
            )
            service.close_session(
                session.session_id,
                final_outcome="improvement",
                confidence_predicted=1.0,
                confidence_actual=1.0,
                patch_id=artifacts.get("blueprint", ""),
            )
        except Exception:
            pass
