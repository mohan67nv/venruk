"""Signed intelligence bundle export (TF-2/TF-5)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class SignedIntelligenceBundle:
    bundle_version: str
    scan_id: str
    payload_hash: str
    signature: str
    created_at: datetime
    payload: dict[str, Any]


def sign_bundle(scan_id: str, payload: dict[str, Any]) -> SignedIntelligenceBundle:
    """Create a signed bundle (HMAC placeholder until TF-5 Ed25519)."""
    serialized = json.dumps(payload, sort_keys=True, default=str)
    payload_hash = hashlib.sha256(serialized.encode()).hexdigest()
    signature = hashlib.sha256(f"venruk:{payload_hash}".encode()).hexdigest()
    return SignedIntelligenceBundle(
        bundle_version="intelligence-bundle.v1",
        scan_id=scan_id,
        payload_hash=payload_hash,
        signature=signature,
        created_at=datetime.now(UTC),
        payload=payload,
    )
