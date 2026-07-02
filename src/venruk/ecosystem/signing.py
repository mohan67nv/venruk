"""P6-7 — Ed25519 manifest signing and verification."""
from __future__ import annotations

import base64
import json
from typing import Any

from venruk.ecosystem.manifest import ConnectorManifest


def canonical_manifest_bytes(manifest: ConnectorManifest) -> bytes:
    payload = {
        "schema_version": manifest.schema_version,
        "plugin_id": manifest.plugin_id,
        "name": manifest.name,
        "vendor": manifest.vendor,
        "version": manifest.version,
        "category": manifest.category,
        "capabilities": list(manifest.capabilities),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def sign_manifest(manifest: ConnectorManifest, private_key: Any) -> ConnectorManifest:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("private_key must be Ed25519PrivateKey")
    signature = private_key.sign(canonical_manifest_bytes(manifest))
    encoded = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return ConnectorManifest(
        plugin_id=manifest.plugin_id,
        name=manifest.name,
        vendor=manifest.vendor,
        version=manifest.version,
        category=manifest.category,
        capabilities=manifest.capabilities,
        schema_version=manifest.schema_version,
        signature=encoded,
        certified=manifest.certified,
        certified_at=manifest.certified_at,
    )


def verify_manifest_signature(manifest: ConnectorManifest, public_key: Any) -> bool:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature

    if not manifest.signature:
        return False
    if not isinstance(public_key, Ed25519PublicKey):
        raise TypeError("public_key must be Ed25519PublicKey")
    pad = "=" * (-len(manifest.signature) % 4)
    try:
        raw = base64.urlsafe_b64decode(manifest.signature + pad)
        public_key.verify(raw, canonical_manifest_bytes(manifest))
        return True
    except (InvalidSignature, ValueError):
        return False
