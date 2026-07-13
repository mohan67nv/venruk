"""P6-9 — outcome benchmark dashboard API routes."""
from __future__ import annotations

from pathlib import Path

from fastapi import Depends, HTTPException

from venruk.dashboard.enterprise import require_scope
from venruk.trust.identity import IdentityContext
from venruk.trust.scopes import Scope


def register_benchmark_routes(app, *, project_root: Path) -> None:
    @app.get("/api/benchmark/opt-in")
    def get_benchmark_opt_in(
        tenant_id: str = "default",
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_READ)),
    ) -> dict:
        del identity
        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        root = Path(project_root_param or project_root)
        return OutcomeBenchmarkService(root).get_opt_in(tenant_id)

    @app.post("/api/benchmark/opt-in")
    def set_benchmark_opt_in(
        tenant_id: str = "default",
        enabled: bool = True,
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict:
        del identity
        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        root = Path(project_root_param or project_root)
        return OutcomeBenchmarkService(root).set_opt_in(tenant_id, enabled)

    @app.get("/api/benchmark/outcomes")
    def get_benchmark_outcomes(
        metric: str = "health_score",
        cohort_key: str = "general|medium|tech",
        your_value: float = 72.5,
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_READ)),
    ) -> dict:
        del identity
        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        root = Path(project_root_param or project_root)
        peer = OutcomeBenchmarkService(root).peer_improvement(
            cohort_key=cohort_key,
            metric=metric,
            your_value=your_value,
        )
        return {"status": "ok", "benchmark": peer}

    @app.post("/api/benchmark/contribute")
    def contribute_benchmark_outcome(
        tenant_id: str = "default",
        cohort_key: str = "general|medium|tech",
        metric: str = "health_score",
        before: float = 60.0,
        after: float = 72.0,
        project_root_param: str | None = None,
        identity: IdentityContext = Depends(require_scope(Scope.ORG_ADMIN)),
    ) -> dict:
        del identity
        from venruk.saas.benchmark_service import OutcomeBenchmarkService

        root = Path(project_root_param or project_root)
        service = OutcomeBenchmarkService(root)
        try:
            result = service.contribute_outcome(
                tenant_id=tenant_id,
                cohort_key=cohort_key,
                metric=metric,
                before=before,
                after=after,
            )
        except PermissionError as exc:
            raise HTTPException(403, str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return {"status": "ok", **result}
