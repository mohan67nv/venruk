"""P6-7 — connector certification pipeline."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from venruk.ecosystem.manifest import ConnectorManifest, validate_manifest
from venruk.ecosystem.revocation import RevocationStore
from venruk.ecosystem.signing import verify_manifest_signature


@dataclass(frozen=True)
class CertificationResult:
    plugin_id: str
    passed: bool
    checks: tuple[str, ...]
    failed_checks: tuple[str, ...]
    certified_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "plugin_id": self.plugin_id,
            "passed": self.passed,
            "checks": list(self.checks),
            "failed_checks": list(self.failed_checks),
            "certified_at": self.certified_at,
        }


class ConnectorCertificationPipeline:
    """Certify marketplace connectors (Backstage, Jira, PagerDuty, Slack)."""

    REQUIRED_CHECKS = ("manifest_valid", "signature_valid", "integration_smoke", "not_revoked")

    def certify(
        self,
        manifest: ConnectorManifest,
        *,
        public_key: Any,
        smoke_ok: bool = True,
        revocation_store: RevocationStore | None = None,
    ) -> CertificationResult:
        checks: list[str] = []
        failed: list[str] = []

        if validate_manifest(manifest):
            checks.append("manifest_valid")
        else:
            failed.append("manifest_valid")

        if verify_manifest_signature(manifest, public_key):
            checks.append("signature_valid")
        else:
            failed.append("signature_valid")

        if smoke_ok:
            checks.append("integration_smoke")
        else:
            failed.append("integration_smoke")

        if revocation_store is not None and revocation_store.is_revoked(manifest.plugin_id):
            failed.append("not_revoked")
        else:
            checks.append("not_revoked")

        passed = not failed
        certified_at = datetime.now(UTC).isoformat() if passed else ""
        return CertificationResult(
            plugin_id=manifest.plugin_id,
            passed=passed,
            checks=tuple(checks),
            failed_checks=tuple(failed),
            certified_at=certified_at,
        )

    def certify_batch(
        self,
        manifests: tuple[ConnectorManifest, ...],
        *,
        public_key: Any,
        smoke_results: dict[str, bool] | None = None,
        revocation_store: RevocationStore | None = None,
    ) -> tuple[CertificationResult, ...]:
        smoke = smoke_results or {}
        return tuple(
            self.certify(
                manifest,
                public_key=public_key,
                smoke_ok=smoke.get(manifest.plugin_id, True),
                revocation_store=revocation_store,
            )
            for manifest in manifests
        )
