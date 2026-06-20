"""Fleet registry persistence for Gen2 orchestration."""
from __future__ import annotations

import json
import os
import fcntl
from dataclasses import asdict
from pathlib import Path
from typing import Any

from venruk.fabric.descriptor import RepositoryDescriptor
from venruk.fabric.fabric import EngineeringIntelligenceFabric


def default_registry_path(project_root: Path) -> Path:
    return project_root / ".venruk" / "fleet-registry.json"


def save_fleet_registry(fabric: EngineeringIntelligenceFabric, path: Path) -> None:
    """Persist registered repositories to JSON with file locking."""
    path.parent.mkdir(parents=True, exist_ok=True)
    repos = []
    for desc in fabric.repositories():
        data = asdict(desc) if hasattr(desc, "__dataclass_fields__") else desc.to_dict()
        repos.append(_serialize_descriptor(data))
    payload = {
        "version": "fleet-registry.v1",
        "organization_id": getattr(
            fabric.organization_memory, "organization_id", "default"
        ),
        "repositories": repos,
    }
    content = json.dumps(payload, indent=2, default=str)
    # Atomic write with lock
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.write(content)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    os.replace(tmp, path)


def load_fleet_registry(path: Path) -> EngineeringIntelligenceFabric:
    """Load fabric from a fleet registry file."""
    from venruk.fabric import FabricConfig

    raw = json.loads(path.read_text())
    org_id = raw.get("organization_id", "default")
    fabric = EngineeringIntelligenceFabric(config=FabricConfig(organization_id=org_id))
    for item in raw.get("repositories", []):
        desc = _descriptor_from_dict(item)
        fabric.register_repository(desc)
    return fabric


def _serialize_descriptor(data: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in data.items():
        if hasattr(value, "value"):
            out[key] = value.value
        elif hasattr(value, "isoformat"):
            out[key] = value.isoformat()
        else:
            out[key] = value
    return out


def _descriptor_from_dict(data: dict[str, Any]) -> RepositoryDescriptor:
    """Reconstruct RepositoryDescriptor from JSON dict."""
    return RepositoryDescriptor.build(
        repo_id=data.get("repo_id", ""),
        display_name=data.get("display_name", data.get("repo_id", "")),
        repo_path=data.get("repo_path", ""),
        remote_url=data.get("remote_url", ""),
        owner=data.get("owner", ""),
        domain=data.get("domain", ""),
        team=data.get("team", ""),
    )
