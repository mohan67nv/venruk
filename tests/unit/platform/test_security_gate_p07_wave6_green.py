"""P-07 Wave 6 — blocking security gate + image signature stub."""

from __future__ import annotations

import subprocess
from pathlib import Path


def test_security_gate_script_exists_and_runs_bandit() -> None:
    script = Path("scripts/ci/security-gate.sh")
    assert script.is_file()
    assert script.stat().st_mode & 0o111
    result = subprocess.run(
        ["bash", str(script)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Bandit gate OK" in result.stdout


def test_security_gate_workflow_is_blocking() -> None:
    workflow = Path(".github/workflows/security-gate.yml").read_text(encoding="utf-8")
    assert "security-gate.sh" in workflow
    assert "exit-code: 1" in workflow


def test_verify_image_signature_graceful_without_cosign() -> None:
    result = subprocess.run(
        ["bash", "scripts/release/verify_image_signature.sh", "venruk:stable"],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "cosign" in result.stdout.lower()


def test_multi_az_and_rto_rpo_docs_present() -> None:
    multi_az = Path("docs/operations/MULTI_AZ_DEPLOYMENT.md")
    attestation = Path("docs/operations/RTO_RPO_ATTESTATION_TEMPLATE.md")
    assert multi_az.is_file()
    assert attestation.is_file()
    assert "Multi-AZ" in multi_az.read_text(encoding="utf-8")
    assert "RTO" in attestation.read_text(encoding="utf-8")
