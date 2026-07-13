"""P6-7 — marketplace manifest signing."""
from __future__ import annotations

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.ecosystem.manifest import ConnectorManifest, validate_manifest
from venruk.ecosystem.signing import sign_manifest, verify_manifest_signature


def test_sign_and_verify_connector_manifest() -> None:
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    manifest = ConnectorManifest(
        plugin_id="jira",
        name="Jira Outcomes",
        vendor="venruk",
        version="1.0.0",
        category="workflow",
        capabilities=("finding.export",),
    )
    signed = sign_manifest(manifest, private_key)
    assert signed.signature
    assert validate_manifest(signed)
    assert verify_manifest_signature(signed, public_key)


def test_tampered_manifest_fails_verification() -> None:
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    signed = sign_manifest(
        ConnectorManifest(
            plugin_id="slack",
            name="Slack",
            vendor="venruk",
            version="1.0.0",
            category="messaging",
        ),
        private_key,
    )
    tampered = ConnectorManifest(
        plugin_id="slack",
        name="Slack Evil",
        vendor="venruk",
        version="1.0.0",
        category="messaging",
        signature=signed.signature,
    )
    assert not verify_manifest_signature(tampered, public_key)
