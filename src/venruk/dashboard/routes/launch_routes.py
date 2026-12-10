"""P-09 Wave 1 — launch readiness BFF routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI

from venruk.product.launch.day_one_journey import day_one_manifest, verify_day_one_evidence
from venruk.product.launch.docs_index import launch_docs_manifest, verify_launch_docs
from venruk.product.launch.exit_gates import assess_exit_gates
from venruk.product.launch.ga_checklist import assess_ga_readiness, ga_checklist_manifest, verify_ga_checklist
from venruk.product.launch.ga_declaration import assess_ga_declaration_gate, ga_declaration_manifest
from venruk.product.launch.gap_closure import assess_gap_debt_gate, gap_closure_manifest
from venruk.product.launch.pypi_packaging import assess_pypi_packaging_gate, stranger_install_manifest
from venruk.product.launch.release_playbook import assess_release_playbook_gate, release_playbook_manifest
from venruk.product.launch.responsive_spec import assess_launch_readiness, responsive_spec_manifest
from venruk.product.launch.visual_regression import (
    assess_visual_regression_gate,
    visual_regression_manifest,
)
from venruk.product.launch.vds_themes import verify_launch_themes


def register_launch_routes(app: FastAPI, project_root: Path | str) -> None:
    root = Path(project_root).resolve()

    @app.get("/v1/api/launch/day-one")
    def get_day_one_journey() -> dict[str, Any]:
        manifest = day_one_manifest()
        verification = verify_day_one_evidence(root)
        return {
            "status": "ok",
            "manifest": manifest,
            "verification": verification,
            "ready_for_journey_demo": verification["all_evidence_present"],
        }

    @app.get("/v1/api/launch/docs")
    def get_launch_docs() -> dict[str, Any]:
        manifest = launch_docs_manifest()
        verification = verify_launch_docs(root)
        return {
            "status": "ok",
            "manifest": manifest,
            "verification": verification,
            "docs_ready": verification["all_docs_present"],
        }

    @app.get("/v1/api/launch/responsive")
    def get_responsive_spec() -> dict[str, Any]:
        return {"status": "ok", "spec": responsive_spec_manifest()}

    @app.get("/v1/api/launch/readiness")
    def get_launch_readiness() -> dict[str, Any]:
        day_one = verify_day_one_evidence(root)
        docs = verify_launch_docs(root)
        themes = verify_launch_themes(root)
        readiness = assess_launch_readiness(
            day_one_ready=day_one["all_evidence_present"],
            docs_ready=docs["all_docs_present"],
            themes_ready=themes["all_themes_shipped"],
        )
        return {"status": "ok", **readiness}

    @app.get("/v1/api/launch/exit-gates")
    def get_launch_exit_gates() -> dict[str, Any]:
        gates = assess_exit_gates(root)
        return {"status": "ok", **gates}

    @app.get("/v1/api/launch/ga-checklist")
    def get_ga_checklist() -> dict[str, Any]:
        readiness = assess_ga_readiness(root)
        return {"status": "ok", **readiness}

    @app.get("/v1/api/launch/ga-checklist/manifest")
    def get_ga_checklist_manifest() -> dict[str, Any]:
        return {"status": "ok", "manifest": ga_checklist_manifest()}

    @app.get("/v1/api/launch/visual-regression")
    def get_visual_regression_gate() -> dict[str, Any]:
        gate = assess_visual_regression_gate(root)
        return {"status": "ok", **gate}

    @app.get("/v1/api/launch/visual-regression/manifest")
    def get_visual_regression_manifest() -> dict[str, Any]:
        return {"status": "ok", "manifest": visual_regression_manifest(root)}

    @app.get("/v1/api/launch/pypi-packaging")
    def get_pypi_packaging_gate() -> dict[str, Any]:
        gate = assess_pypi_packaging_gate(root)
        return {"status": "ok", **gate}

    @app.get("/v1/api/launch/pypi-packaging/manifest")
    def get_pypi_packaging_manifest() -> dict[str, Any]:
        return {"status": "ok", "manifest": stranger_install_manifest()}

    @app.get("/v1/api/launch/release-playbook")
    def get_release_playbook_gate() -> dict[str, Any]:
        gate = assess_release_playbook_gate(root)
        return {"status": "ok", **gate}

    @app.get("/v1/api/launch/release-playbook/manifest")
    def get_release_playbook_manifest() -> dict[str, Any]:
        return {"status": "ok", "manifest": release_playbook_manifest()}

    @app.get("/v1/api/launch/gap-closure")
    def get_gap_closure_gate() -> dict[str, Any]:
        gate = assess_gap_debt_gate(root)
        return {"status": "ok", **gate}

    @app.get("/v1/api/launch/gap-closure/manifest")
    def get_gap_closure_manifest() -> dict[str, Any]:
        return {"status": "ok", "manifest": gap_closure_manifest()}

    @app.get("/v1/api/launch/ga-declaration")
    def get_ga_declaration_gate() -> dict[str, Any]:
        gate = assess_ga_declaration_gate(root)
        return {"status": "ok", **gate}

    @app.get("/v1/api/launch/ga-declaration/manifest")
    def get_ga_declaration_manifest() -> dict[str, Any]:
        return {"status": "ok", "manifest": ga_declaration_manifest()}
