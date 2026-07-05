"""ENG-0710 — Capability Runtime — ENG-* invocation via registry (Sprint 6)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from venruk.app.job_orchestrator import get_job_orchestrator
from venruk.engineering_os.result import CapabilityInvokeResult
from venruk.platform.eng_capability_registry import EngCapabilityRegistry


class CapabilityRuntime:
    """Resolve and execute ENG-* capabilities through ENG-0008 registry."""

    ENG_ID = "ENG-0710"

    def __init__(
        self,
        registry: EngCapabilityRegistry | None = None,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        if registry is None:
            from venruk.platform.eng_capability_registry import get_eng_capability_registry

            registry = get_eng_capability_registry()
        self._registry = registry
        self._root = Path(project_root or ".").resolve()

    def invoke(
        self,
        eng_id: str,
        *,
        tenant_id: str = "default",
        actor: str = "system",
        **kwargs: Any,
    ) -> CapabilityInvokeResult:
        record = self._registry.get(eng_id)
        result: dict[str, Any] = {"tenant_id": tenant_id, "actor": actor}

        if eng_id == "ENG-0704":
            record_job = get_job_orchestrator().submit_workspace_build(
                str(kwargs.get("project_root", self._root)),
                tenant_id=tenant_id,
                persist=bool(kwargs.get("persist", False)),
            )
            result["job"] = record_job.to_dict()
            status = "executed"
        elif eng_id == "ENG-0702":
            from venruk.workflow.engine import ReviewEngine

            engine = ReviewEngine()
            result["workflow_engine"] = type(engine).__module__
            status = "resolved"
        elif eng_id == "ENG-0703":
            from venruk.fleet.scheduler import FleetSnapshotScheduler

            result["scheduler"] = FleetSnapshotScheduler.__name__
            status = "resolved"
        else:
            status = "resolved"
            result["module"] = record.module

        return CapabilityInvokeResult(
            eng_id=eng_id,
            status=status,
            module=record.module,
            capability_status=record.status,
            result=result,
        )


_runtime: CapabilityRuntime | None = None


def get_capability_runtime(
    *,
    project_root: Path | str | None = None,
) -> CapabilityRuntime:
    global _runtime
    if _runtime is None or project_root is not None:
        _runtime = CapabilityRuntime(project_root=project_root)
    return _runtime


def reset_capability_runtime() -> None:
    global _runtime
    _runtime = None
