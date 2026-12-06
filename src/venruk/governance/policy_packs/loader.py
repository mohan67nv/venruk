"""Policy pack format v1 loader stub — INTEL-B2-5 / P-08."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

POLICY_PACK_SCHEMA = "policy-pack/1.0"


def load_policy_pack(path: Path | str) -> dict[str, Any]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    if payload.get("schema") != POLICY_PACK_SCHEMA:
        raise ValueError(f"Unsupported policy pack schema: {payload.get('schema')}")
    return payload


def default_soc2_readiness_pack() -> dict[str, Any]:
    return {
        "schema": POLICY_PACK_SCHEMA,
        "pack_id": "soc2-baseline",
        "slots": {
            "access_control": "CC6.1",
            "monitoring": "CC7.1",
            "change_management": "CC8.1",
        },
        "rules": [],
    }
