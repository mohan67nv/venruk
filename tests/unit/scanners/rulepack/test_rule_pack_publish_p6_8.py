"""P6-8 — rule pack publish workflow with signature."""
from __future__ import annotations

import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from venruk.scanners.rulepack.publish import RulePackPublisher, sign_rulepack, verify_rulepack_signature
from venruk.scanners.rulepack.sdk import CustomRuleSpec


def test_rule_pack_publish_sign_verify_and_persist(tmp_path: Path) -> None:
    private_key = Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    specs = [
        CustomRuleSpec.from_dict(
            {
                "rule_id": "CC-CUSTOM-010",
                "title": "Hardcoded password",
                "pattern": r"password\s*=",
                "language": "python",
            }
        )
    ]
    manifest, rules = RulePackPublisher.build_from_specs(
        pack_id="org-acme-custom",
        name="Acme Custom Rules",
        version="1.0.0",
        specs=specs,
    )
    publication = sign_rulepack(manifest, rules, private_key)
    assert verify_rulepack_signature(publication, public_key)

    publisher = RulePackPublisher(tmp_path)
    path = publisher.publish(publication)
    assert path.is_file()
    loaded = publisher.list_publications()
    assert len(loaded) == 1
    assert loaded[0].manifest.pack_id == "org-acme-custom"

    evidence = {
        "sprint": "P6-8",
        "pack_id": publication.manifest.pack_id,
        "version": publication.manifest.version,
        "rule_count": publication.manifest.rule_count,
        "signature_present": bool(publication.signature),
        "status": "passed",
    }
    out = Path("docs/architecture/03-integration/phase6/evidence/p6-8-rule-pack-publish.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
