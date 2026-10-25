"""OLP /v1/api/product/learning/* routes (L1, program §13)."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from fastapi import FastAPI, HTTPException, Request

if TYPE_CHECKING:
    from pathlib import Path


def register_learning_routes(app: FastAPI, root: Path) -> None:
    from venruk.product.feature_flags import is_product_enabled
    from venruk.product.learning import (
        LEARNING_RUN_SUMMARY_VERSION,
        ORGANIZATION_PATTERN_VERSION,
        OUTCOME_RECORD_VERSION,
        VALIDATION_VERDICT_VERSION,
        get_learning_service,
    )

    def _require_learning() -> None:
        if not is_product_enabled("product.learning"):
            raise HTTPException(
                status_code=404,
                detail="Product capability 'product.learning' is disabled",
            )

    @app.post("/v1/api/product/learning/outcomes")
    async def post_learning_outcome(request: Request) -> dict[str, Any]:
        _require_learning()
        body = await request.json()
        try:
            record = get_learning_service(project_root=root).ingest_outcome_dict(body)
        except (KeyError, TypeError, ValueError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {
            "status": "ok",
            "schema": OUTCOME_RECORD_VERSION,
            "outcome": record.to_dict(),
        }

    @app.get("/v1/api/product/learning/outcomes")
    def get_learning_outcomes(
        organization: str | None = None,
        source: str | None = None,
    ) -> dict[str, Any]:
        _require_learning()
        outcomes = get_learning_service(project_root=root).list_outcomes(
            organization=organization,
            source=source,
        )
        return {
            "status": "ok",
            "schema": OUTCOME_RECORD_VERSION,
            "count": len(outcomes),
            "outcomes": [o.to_dict() for o in outcomes],
        }

    @app.post("/v1/api/product/learning/seed")
    async def post_learning_seed(request: Request) -> dict[str, Any]:
        _require_learning()
        body = await request.json()
        force = bool(body.get("force", False))
        result = get_learning_service(project_root=root).ingest_seed_corpus(force=force)
        return {
            "status": "ok",
            "schema": "learning-seed-ingest/1.0",
            "result": result.to_dict(),
        }

    @app.get("/v1/api/product/learning/coverage")
    def get_learning_coverage() -> dict[str, Any]:
        _require_learning()
        metrics = get_learning_service(project_root=root).coverage()
        return {
            "status": "ok",
            "schema": "learning-coverage/1.0",
            "coverage": metrics,
        }

    @app.post("/v1/api/product/learning/run")
    async def post_learning_run(request: Request) -> dict[str, Any]:
        _require_learning()
        body = await request.json()
        organization = str(body.get("organization", "default"))
        window_days = body.get("window_days")
        summary = get_learning_service(project_root=root).run_learning(
            organization=organization,
            window_days=int(window_days) if window_days is not None else None,
            repository=str(body.get("repository", "")),
        )
        return {
            "status": "ok",
            "schema": LEARNING_RUN_SUMMARY_VERSION,
            "run": summary.to_dict(),
        }

    @app.get("/v1/api/product/learning/patterns")
    def get_learning_patterns(organization: str | None = None) -> dict[str, Any]:
        _require_learning()
        patterns = get_learning_service(project_root=root).list_patterns(
            organization=organization
        )
        return {
            "status": "ok",
            "schema": ORGANIZATION_PATTERN_VERSION,
            "count": len(patterns),
            "patterns": [p.to_dict() for p in patterns],
        }

    @app.get("/v1/api/product/learning/summary")
    def get_learning_summary(organization: str = "default") -> dict[str, Any]:
        _require_learning()
        payload = get_learning_service(project_root=root).learning_summary(
            organization=organization
        )
        return {
            "status": "ok",
            "schema": LEARNING_RUN_SUMMARY_VERSION,
            "summary": payload,
        }

    @app.get("/v1/api/product/learning/calibration")
    def get_learning_calibration(
        organization: str = "default",
        strategy_class: str = "execution",
    ) -> dict[str, Any]:
        _require_learning()
        from venruk.product.learning.models import CALIBRATION_MODEL_VERSION

        report = get_learning_service(project_root=root).calibration_report(
            organization=organization,
            strategy_class=strategy_class,
        )
        return {
            "status": "ok",
            "schema": CALIBRATION_MODEL_VERSION,
            "calibration": report,
        }

    @app.get("/v1/api/product/learning/validation")
    def get_learning_validation(organization: str | None = None) -> dict[str, Any]:
        _require_learning()
        report = get_learning_service(project_root=root).validation_report(
            organization=organization
        )
        return {
            "status": "ok",
            "schema": VALIDATION_VERDICT_VERSION,
            "validation": report,
        }

    @app.get("/v1/api/product/learning/wisdom")
    def get_learning_wisdom(organization: str = "default") -> dict[str, Any]:
        _require_learning()
        from venruk.product.learning.models import WISDOM_ENTRY_VERSION

        report = get_learning_service(project_root=root).wisdom_report(
            organization=organization
        )
        return {
            "status": "ok",
            "schema": WISDOM_ENTRY_VERSION,
            "wisdom": report,
        }

    @app.get("/v1/api/product/learning/organization")
    def get_learning_organization(organization: str = "default") -> dict[str, Any]:
        _require_learning()
        payload = get_learning_service(project_root=root).organization_report(
            organization=organization
        )
        return {
            "status": "ok",
            "schema": "learning-organization/1.0",
            "organization": payload,
        }

    @app.get("/v1/api/product/learning/readiness")
    def get_learning_readiness() -> dict[str, Any]:
        _require_learning()
        from venruk.product.learning.readiness import GEN10_READINESS_VERSION

        report = get_learning_service(project_root=root).readiness_report()
        return {
            "status": "ok",
            "schema": GEN10_READINESS_VERSION,
            "readiness": report,
        }
