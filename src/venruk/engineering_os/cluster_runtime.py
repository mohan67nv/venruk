"""ENG-0717 — Cluster Runtime (Gen6, flag-gated: gen6_cluster_runtime).

Distributed worker coordination for scale-out execution. Tracks cluster nodes,
heartbeats, and job assignment across coordinator/worker roles. Composes
Platform Runtime (ENG-0701) health checks — does not duplicate pipeline logic.

Gated behind ``gen6_cluster_runtime`` (default OFF).
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from venruk.engineering_os.platform_runtime import PlatformRuntime

CLUSTER_RUNTIME_VERSION = "cluster-runtime/1.0"
_FLAG = "gen6_cluster_runtime"

NodeRole = Literal["coordinator", "worker"]
NodeStatus = Literal["online", "offline", "draining"]


class ClusterRuntimeError(Exception):
    """Raised on invalid node operations or assignment failures."""


@dataclass(frozen=True)
class ClusterNode:
    node_id: str
    role: NodeRole
    status: NodeStatus
    last_heartbeat: str
    labels: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "role": self.role,
            "status": self.status,
            "last_heartbeat": self.last_heartbeat,
            "labels": dict(self.labels),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ClusterNode:
        return cls(
            node_id=str(data["node_id"]),
            role=data.get("role", "worker"),  # type: ignore[arg-type]
            status=data.get("status", "online"),  # type: ignore[arg-type]
            last_heartbeat=str(data.get("last_heartbeat", "")),
            labels=dict(data.get("labels", {})),
        )


class ClusterNodeStore:
    """Append-only node registry with latest-state resolution."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._path = self._root / ".venruk" / "cluster" / "nodes.jsonl"
        self._path.parent.mkdir(parents=True, exist_ok=True)

    def upsert(self, node: ClusterNode) -> None:
        with self._path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(node.to_dict()) + "\n")

    def list_latest(self) -> list[ClusterNode]:
        latest: dict[str, ClusterNode] = {}
        if not self._path.exists():
            return []
        for line in self._path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            node = ClusterNode.from_dict(json.loads(line))
            latest[node.node_id] = node
        return list(latest.values())


class ClusterRuntime:
    """ENG-0717 — distributed runtime coordination."""

    ENG_ID = "ENG-0717"

    def __init__(
        self,
        project_root: Path | str,
        *,
        flags: Any | None = None,
        platform: PlatformRuntime | None = None,
    ) -> None:
        self._root = Path(project_root).resolve()
        if flags is None:
            from venruk.engineering_os.feature_flags import FeatureFlagsRuntime

            flags = FeatureFlagsRuntime()
        self._flags = flags
        self._store = ClusterNodeStore(self._root)
        self._platform = platform or PlatformRuntime(project_root=self._root)
        self._assignments: dict[str, str] = {}

    @property
    def enabled(self) -> bool:
        return self._flags.is_enabled(_FLAG)

    def _guard(self) -> None:
        if not self.enabled:
            raise PermissionError(
                f"Feature flag '{_FLAG}' is disabled — Cluster Runtime unavailable"
            )

    def _now(self) -> str:
        return datetime.now(UTC).isoformat()

    def register_node(
        self,
        *,
        node_id: str | None = None,
        role: NodeRole = "worker",
        labels: dict[str, str] | None = None,
    ) -> ClusterNode:
        self._guard()
        nid = node_id or f"node-{uuid.uuid4().hex[:8]}"
        node = ClusterNode(
            node_id=nid,
            role=role,
            status="online",
            last_heartbeat=self._now(),
            labels=labels or {},
        )
        self._store.upsert(node)
        return node

    def heartbeat(self, node_id: str, *, status: NodeStatus = "online") -> ClusterNode:
        self._guard()
        nodes = {n.node_id: n for n in self._store.list_latest()}
        existing = nodes.get(node_id)
        if existing is None:
            raise ClusterRuntimeError(f"unknown node: {node_id}")
        updated = ClusterNode(
            node_id=node_id,
            role=existing.role,
            status=status,
            last_heartbeat=self._now(),
            labels=existing.labels,
        )
        self._store.upsert(updated)
        return updated

    def list_nodes(self, *, role: NodeRole | None = None) -> list[dict[str, Any]]:
        self._guard()
        nodes = self._store.list_latest()
        if role:
            nodes = [n for n in nodes if n.role == role]
        return [n.to_dict() for n in nodes]

    def assign_job(self, job_id: str, *, role: NodeRole = "worker") -> dict[str, Any]:
        """Assign a job to the least-loaded online node of the given role."""
        self._guard()
        if not job_id.strip():
            raise ClusterRuntimeError("job_id is required")
        candidates = [
            n for n in self._store.list_latest() if n.role == role and n.status == "online"
        ]
        if not candidates:
            raise ClusterRuntimeError(f"no online nodes with role '{role}'")
        load: dict[str, int] = {n.node_id: 0 for n in candidates}
        for assigned_node in self._assignments.values():
            if assigned_node in load:
                load[assigned_node] += 1
        node_id = min(load, key=load.get)  # type: ignore[arg-type]
        self._assignments[job_id] = node_id
        return {
            "job_id": job_id,
            "node_id": node_id,
            "role": role,
            "schema": CLUSTER_RUNTIME_VERSION,
        }

    def cluster_health(self) -> dict[str, Any]:
        """Combine platform readiness with cluster node telemetry."""
        self._guard()
        nodes = self._store.list_latest()
        online = [n for n in nodes if n.status == "online"]
        _code, readiness = self._platform.readiness()
        return {
            "schema": CLUSTER_RUNTIME_VERSION,
            "eng_id": self.ENG_ID,
            "node_count": len(nodes),
            "online_count": len(online),
            "coordinator_count": sum(1 for n in nodes if n.role == "coordinator"),
            "worker_count": sum(1 for n in nodes if n.role == "worker"),
            "assignment_count": len(self._assignments),
            "platform_ready": readiness.get("status") == "ok",
            "platform_readiness": readiness,
        }


_runtime: ClusterRuntime | None = None


def get_cluster_runtime(project_root: Path | str = ".") -> ClusterRuntime:
    global _runtime
    root = Path(project_root).resolve()
    if _runtime is None or _runtime._root != root:
        _runtime = ClusterRuntime(root)
    return _runtime


def reset_cluster_runtime() -> None:
    global _runtime
    _runtime = None
