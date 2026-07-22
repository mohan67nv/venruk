"""P-09 Wave 1 — launch readiness BFF routes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import FastAPI

from venruk.product.launch.day_one_journey import day_one_manifest, verify_day_one_evidence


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
