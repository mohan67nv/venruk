"""ENG-0712 — Command Bus — typed OS commands (Sprint 6)."""
from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any, Callable

from venruk.app.job_orchestrator import get_job_orchestrator
from venruk.engineering_os.agent_runtime import AgentRuntime
from venruk.engineering_os.result import CommandDispatchResult
from venruk.platform.scan_manager import ScanManager
from venruk.trust.audit import AuditEmitter, AuditEvent, FilesystemAuditSink

CommandHandler = Callable[..., dict[str, Any]]

_REGISTERED_COMMANDS = frozenset(
    {
        "scan.run",
        "workspace.build",
        "fleet.scan",
        "agent.propose",
        "capability.invoke",
    }
)


class CommandBus:
    """
    Typed command dispatch — delegates to Job Engine, Scan Manager, Agent Runtime.

    Production surfaces SHOULD dispatch through EngineeringOSCoordinator, not ad-hoc.
    """

    ENG_ID = "ENG-0712"

    def __init__(
        self,
        *,
        project_root: Path | str | None = None,
        agent_runtime: AgentRuntime | None = None,
        audit_log_path: Path | str | None = None,
    ) -> None:
        self._root = Path(project_root or ".").resolve()
        self._agent = agent_runtime or AgentRuntime()
        audit_path = Path(audit_log_path or self._root / ".venruk/store/os_command_audit.jsonl")
        self._audit = AuditEmitter(FilesystemAuditSink(audit_path))

    def registered_commands(self) -> tuple[str, ...]:
        return tuple(sorted(_REGISTERED_COMMANDS))

    def dispatch(
        self,
        command: str,
        *,
        payload: dict[str, Any] | None = None,
        actor: str = "system",
        tenant_id: str = "default",
    ) -> CommandDispatchResult:
        normalized = command.strip().lower()
        if normalized not in _REGISTERED_COMMANDS:
            return CommandDispatchResult(
                command=command,
                status="rejected",
                audit_id="",
                error=f"Unknown command: {command}",
            )

        audit_id = f"oscmd-{uuid.uuid4().hex[:12]}"
        body = dict(payload or {})
        self._audit.emit(
            AuditEvent(
                event_type="os.command.dispatched",
                actor=actor,
                resource_type="command",
                resource_id=audit_id,
                tenant_id=tenant_id,
                metadata={"command": normalized},
            )
        )

        try:
            result = self._execute(normalized, body, tenant_id=tenant_id, actor=actor)
            status = "succeeded"
            error = ""
        except Exception as exc:
            result = {}
            status = "failed"
            error = str(exc)[:500]

        self._audit.emit(
            AuditEvent(
                event_type="os.command.completed",
                actor=actor,
                resource_type="command",
                resource_id=audit_id,
                tenant_id=tenant_id,
                metadata={"command": normalized, "status": status},
            )
        )
        return CommandDispatchResult(
            command=normalized,
            status=status,
            audit_id=audit_id,
            result=result,
            error=error,
        )

    def _execute(
        self,
        command: str,
        payload: dict[str, Any],
        *,
        tenant_id: str,
        actor: str,
    ) -> dict[str, Any]:
        if command == "scan.run":
            manager = ScanManager(self._root)
            repo_id = str(payload.get("repo_id", self._root.name))
            scan_mode = payload.get("scan_mode", "quick")
            from venruk.core.models import ScanMode

            mode = ScanMode(scan_mode) if scan_mode in ScanMode._value2member_map_ else ScanMode.QUICK
            job = manager.trigger_scan(tenant_id=tenant_id, repo_id=repo_id, scan_mode=mode)
            return {"scan_id": job.scan_id, "status": job.status.value}

        if command == "workspace.build":
            record = get_job_orchestrator().submit_workspace_build(
                str(payload.get("project_root", self._root)),
                tenant_id=tenant_id,
                persist=bool(payload.get("persist", False)),
            )
            return {"job_id": record.job_id, "job_type": record.job_type, "status": record.status.value}

        if command == "fleet.scan":
            from venruk.app.job_contracts import FleetScanJob

            job = FleetScanJob(
                tenant_id=tenant_id,
                org_id=str(payload.get("org_id", tenant_id)),
                repo_roots=tuple(payload.get("repo_roots", (str(self._root),))),
            )
            record = get_job_orchestrator().submit_fleet_scan(job)
            return {"job_id": record.job_id, "job_type": record.job_type, "status": record.status.value}

        if command == "agent.propose":
            evidence = tuple(str(x) for x in payload.get("evidence_refs", ()))
            proposal = self._agent.propose(
                str(payload.get("action_type", "scan_schedule")),
                str(payload.get("description", "OS agent proposal")),
                evidence,
                tenant_id=tenant_id,
            )
            return proposal.to_dict()

        if command == "capability.invoke":
            from venruk.engineering_os.capability_runtime import get_capability_runtime

            eng_id = str(payload.get("eng_id", "ENG-0704"))
            invoke = get_capability_runtime(project_root=self._root).invoke(
                eng_id,
                tenant_id=tenant_id,
                actor=actor,
                **{k: v for k, v in payload.items() if k != "eng_id"},
            )
            return invoke.to_dict()

        raise ValueError(f"Unhandled command: {command}")
