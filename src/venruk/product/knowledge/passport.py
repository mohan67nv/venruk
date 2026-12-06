"""Passport Service (K4) — Engineering Passport assembly.

EXTENDS PC-01 ``EngineeringIdentity`` via composition only — no duplicate
identity model (program §10). Timeline merges knowledge objects with Program 12
execution outcomes when available.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from venruk.product.identity.facade import get_identity_service
from venruk.product.knowledge.models import EngineeringPassport, KnowledgeObject, _now_iso

if TYPE_CHECKING:
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace

EXECUTION_OUTCOMES_FILE = "execution_outcomes.jsonl"


def _objects_by_type(objects: list[KnowledgeObject]) -> dict[str, KnowledgeObject]:
    by_type: dict[str, KnowledgeObject] = {}
    for obj in objects:
        if obj.type not in by_type or not obj.stale:
            by_type[obj.type] = obj
    return by_type


def _load_execution_timeline(root: Path, repo_id: str) -> list[dict[str, Any]]:
    path = root / ".venruk" / "store" / EXECUTION_OUTCOMES_FILE
    if not path.exists():
        return []
    entries: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if str(record.get("repository", "")) == repo_id or str(record.get("session_id", "")).startswith("exs."):
            entries.append(
                {
                    "event": "execution.outcome.recorded",
                    "outcome": record.get("final_outcome", ""),
                    "session_id": record.get("session_id", ""),
                    "confidence_actual": record.get("confidence_actual"),
                    "source": "program_12",
                }
            )
    return entries[-20:]


class PassportService:
    """Assemble EngineeringPassport from PC-01 identity + intelligence objects."""

    def __init__(self, *, project_root: Path | str = ".") -> None:
        self._root = Path(project_root).resolve()

    def assemble(
        self,
        workspace: EngineeringWorkspace,
        intelligence: IntelligenceBundle,
        objects: list[KnowledgeObject],
    ) -> EngineeringPassport:
        identity = get_identity_service(project_root=self._root).derive(
            workspace, intelligence=intelligence
        )
        by_type = _objects_by_type(objects)
        eng = intelligence.engineering
        repo = workspace.repository_summary

        capability = by_type.get("capability")
        ownership = by_type.get("ownership")
        risk_obj = by_type.get("risk")
        metric = by_type.get("metric")
        timeline_obj = by_type.get("timeline_entry")

        timeline: list[dict[str, Any]] = []
        if timeline_obj is not None:
            timeline.append(
                {
                    "event": timeline_obj.body.get("event", "scan.completed"),
                    "scan_id": timeline_obj.body.get("scan_id", workspace.scan_id),
                    "score": timeline_obj.body.get("score"),
                    "source": "knowledge_object",
                    "object_id": timeline_obj.object_id,
                }
            )
        timeline.extend(_load_execution_timeline(self._root, workspace.repo_id))

        capabilities: list[dict[str, Any]] = []
        if capability is not None:
            capabilities.append(
                {
                    "title": capability.title,
                    "traits": capability.body.get("traits", []),
                    "maturity": capability.body.get("maturity", {}),
                    "object_id": capability.object_id,
                }
            )

        stack = tuple(
            str(t)
            for t in (identity.engineering_dna.get("traits", []) if identity.engineering_dna else [])
            if t
        )[:12]

        provenance = {
            "schema": "passport-provenance/1.0",
            "generated_by": "venruk/passport-assembler/1.0",
            "source_snapshot_id": workspace.snapshot_id,
            "artifact_refs": [obj.object_id for obj in objects[:5]],
            "agent_runs": [],
            "verification": {
                "status": "unsigned",
                "algorithm": None,
                "signature": None,
                "signed_at": None,
                "signer": None,
            },
        }
        policy_evidence = (
            {
                "schema": "policy-evidence/1.0",
                "policy_pack_id": "soc2-baseline",
                "policy_rule_id": "posture-scan",
                "verdict": "warn" if ws_health_critical(workspace) else "pass",
                "evaluated_at": _now_iso(),
                "evidence_refs": [workspace.scan_id],
            },
        )
        body_for_hash = {
            "repo_id": workspace.repo_id,
            "snapshot_id": workspace.snapshot_id,
            "stack": list(stack),
        }
        content_hash = f"sha256:{hashlib.sha256(json.dumps(body_for_hash, sort_keys=True).encode()).hexdigest()}"

        return EngineeringPassport.build(
            repo_id=workspace.repo_id,
            identity=identity.to_dict(),
            source_snapshot_id=workspace.snapshot_id,
            dna=dict(identity.engineering_dna),
            stack=stack,
            architecture=dict(eng.architecture_summary) if isinstance(eng.architecture_summary, dict) else {},
            capabilities=tuple(capabilities),
            timeline=tuple(timeline),
            ownership=ownership.body if ownership else {},
            health={
                "status": workspace.health.status,
                "score": float(getattr(repo, "overall_score", 0.0)),
                "grade": str(getattr(repo, "grade", "n/a")),
                "metric_object_id": metric.object_id if metric else "",
            },
            risk=risk_obj.body if risk_obj else {},
            content_hash=content_hash,
            attribution={"schema": "attribution/1.0", "summary": "unsigned-stub"},
            provenance=provenance,
            policy_evidence=policy_evidence,
        )


def ws_health_critical(workspace: EngineeringWorkspace) -> bool:
    return workspace.health.status in ("critical", "degraded")
