"""TF-2 Provenance records."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class ProvenanceRecord:
    engine_version: str
    configuration_hash: str
    created_at: datetime
    actor: str = "venruk"


def configuration_hash(config_dict: dict[str, Any]) -> str:
    payload = json.dumps(config_dict, sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def attach_provenance(result: Any, *, engine_version: str, config_dict: dict[str, Any]) -> dict[str, Any]:
    """Attach provenance block to scan metadata."""
    prov = ProvenanceRecord(
        engine_version=engine_version,
        configuration_hash=configuration_hash(config_dict),
        created_at=datetime.now(UTC),
    )
    meta = dict(getattr(result, "metadata", None) or {})
    meta["provenance"] = {
        "engine_version": prov.engine_version,
        "configuration_hash": prov.configuration_hash,
        "created_at": prov.created_at.isoformat(),
        "actor": prov.actor,
    }
    return meta
