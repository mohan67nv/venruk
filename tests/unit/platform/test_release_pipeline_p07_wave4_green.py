"""P-07 Wave 4 — release pipeline (SBOM + evidence)."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path


def test_release_pipeline_scripts_exist() -> None:
    for rel in (
        "scripts/release/generate_release_sbom.sh",
        "scripts/release/record_release_evidence.sh",
    ):
        path = Path(rel)
        assert path.is_file(), rel
        assert path.stat().st_mode & 0o111


def test_generate_release_sbom_writes_cyclonedx() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "sbom.json"
        subprocess.run(
            ["bash", "scripts/release/generate_release_sbom.sh", str(out)],
            check=True,
            capture_output=True,
            text=True,
        )
        payload = json.loads(out.read_text(encoding="utf-8"))
        assert payload.get("bomFormat") == "CycloneDX" or payload.get("components") is not None


def test_record_release_evidence_schema() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "release-evidence.json"
        env = {**os.environ, "VENRUK_RELEASE_REF": "dev", "VENRUK_RELEASE_SBOM": "dist/release/sbom.json"}
        subprocess.run(
            ["bash", "scripts/release/record_release_evidence.sh", str(out)],
            check=True,
            capture_output=True,
            text=True,
            env=env,
        )
        payload = json.loads(out.read_text(encoding="utf-8"))
        assert payload["schema"] == "venruk-release-evidence/1.0"
        assert payload["ref"] == "dev"
        assert payload["status"] == "approved"


def test_production_release_workflow_includes_sbom_and_security() -> None:
    workflow = Path(".github/workflows/production-release.yml").read_text(encoding="utf-8")
    assert "generate_release_sbom.sh" in workflow
    assert "security-gate.sh" in workflow
    assert "verify_airgap_bundle.sh" in workflow
