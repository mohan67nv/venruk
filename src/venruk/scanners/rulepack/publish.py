"""P6-8 — rule pack publish workflow with Ed25519 signature."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from venruk.scanners.rulepack.models import RulePackManifest
from venruk.scanners.rulepack.sdk import CustomRuleSpec


@dataclass(frozen=True)
class PublishedRulePack:
    manifest: RulePackManifest
    rules: tuple[dict[str, Any], ...]
    signature: str = ""
    published_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "manifest": self.manifest.to_dict(),
            "rules": list(self.rules),
            "signature": self.signature,
            "published_at": self.published_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> PublishedRulePack:
        return cls(
            manifest=RulePackManifest(
                pack_id=str(data["manifest"]["pack_id"]),
                name=str(data["manifest"]["name"]),
                version=str(data["manifest"]["version"]),
                description=str(data.get("manifest", {}).get("description", "")),
                languages=tuple(data["manifest"].get("languages", [])),
                rule_count=int(data["manifest"].get("rule_count", len(data.get("rules", [])))),
                tags=tuple(data["manifest"].get("tags", ())),
            ),
            rules=tuple(dict(rule) for rule in data.get("rules", [])),
            signature=str(data.get("signature", "")),
            published_at=str(data.get("published_at", "")),
        )


def canonical_rulepack_bytes(manifest: RulePackManifest, rules: tuple[dict[str, Any], ...]) -> bytes:
    payload = {
        "manifest": manifest.to_dict(),
        "rules": list(rules),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def sign_rulepack(
    manifest: RulePackManifest,
    rules: tuple[dict[str, Any], ...],
    private_key: Any,
) -> PublishedRulePack:
    import base64

    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    if not isinstance(private_key, Ed25519PrivateKey):
        raise TypeError("private_key must be Ed25519PrivateKey")
    signature = private_key.sign(canonical_rulepack_bytes(manifest, rules))
    encoded = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return PublishedRulePack(
        manifest=manifest,
        rules=rules,
        signature=encoded,
        published_at=datetime.now(UTC).isoformat(),
    )


def verify_rulepack_signature(publication: PublishedRulePack, public_key: Any) -> bool:
    import base64

    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    if not publication.signature:
        return False
    if not isinstance(public_key, Ed25519PublicKey):
        raise TypeError("public_key must be Ed25519PublicKey")
    pad = "=" * (-len(publication.signature) % 4)
    try:
        raw = base64.urlsafe_b64decode(publication.signature + pad)
        public_key.verify(raw, canonical_rulepack_bytes(publication.manifest, publication.rules))
        return True
    except (InvalidSignature, ValueError):
        return False


class RulePackPublisher:
    """Publish signed org rule packs to the project store."""

    def __init__(self, project_root: Path | str) -> None:
        self._root = Path(project_root).resolve()
        self._dir = self._root / ".venruk" / "rulepacks" / "published"

    def publish(self, publication: PublishedRulePack) -> Path:
        self._dir.mkdir(parents=True, exist_ok=True)
        path = self._dir / f"{publication.manifest.pack_id}-{publication.manifest.version}.json"
        path.write_text(json.dumps(publication.to_dict(), indent=2), encoding="utf-8")
        return path

    def list_publications(self) -> list[PublishedRulePack]:
        if not self._dir.is_dir():
            return []
        items: list[PublishedRulePack] = []
        for path in sorted(self._dir.glob("*.json")):
            items.append(PublishedRulePack.from_dict(json.loads(path.read_text(encoding="utf-8"))))
        return items

    @staticmethod
    def build_from_specs(
        *,
        pack_id: str,
        name: str,
        version: str,
        specs: list[CustomRuleSpec],
        description: str = "",
    ) -> tuple[RulePackManifest, tuple[dict[str, Any], ...]]:
        languages = sorted({spec.language for spec in specs})
        manifest = RulePackManifest(
            pack_id=pack_id,
            name=name,
            version=version,
            description=description,
            languages=tuple(languages),
            rule_count=len(specs),
            tags=("org-custom", "p6-8"),
        )
        rules = tuple(spec.to_dict() for spec in specs)
        return manifest, rules
