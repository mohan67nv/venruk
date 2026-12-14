"""P-10 Wave 3 — PyPI GA packaging proof and stranger install manifest (G-10)."""

from __future__ import annotations

import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

GA_CLASSIFIER = "Development Status :: 5 - Production/Stable"
GA_VERSION = "1.0.0"
ALPHA_CLASSIFIER = "Development Status :: 3 - Alpha"
PACKAGING_POLICY = "docs/PRODUCTION_READINESS/P-00/GA_PACKAGING_POLICY.md"


@dataclass(frozen=True)
class PackagingProofCheck:
    check_id: str
    title: str
    evidence_path: str


@dataclass(frozen=True)
class StrangerInstallStep:
    step_id: str
    title: str
    command: str | None = None
    evidence_path: str | None = None
    manual_signoff: bool = False


PACKAGING_PROOF_CHECKS: tuple[PackagingProofCheck, ...] = (
    PackagingProofCheck("PKG-01", "Project manifest", "pyproject.toml"),
    PackagingProofCheck("PKG-02", "GA packaging policy", PACKAGING_POLICY),
    PackagingProofCheck("PKG-03", "Changelog", "CHANGELOG.md"),
    PackagingProofCheck("PKG-04", "README install block", "README.md"),
    PackagingProofCheck("PKG-05", "Install script", "install.sh"),
    PackagingProofCheck("PKG-06", "Packaging guide", "docs/engineering/PACKAGING.md"),
    PackagingProofCheck("PKG-07", "Production release workflow", ".github/workflows/production-release.yml"),
    PackagingProofCheck("PKG-08", "Air-gap bundle builder", "scripts/release/build_airgap_bundle.sh"),
    PackagingProofCheck("PKG-09", "Air-gap bundle verifier", "scripts/release/verify_airgap_bundle.sh"),
    PackagingProofCheck("PKG-10", "CLI entrypoint", "src/venruk/cli/app.py"),
)


STRANGER_INSTALL_STEPS: tuple[StrangerInstallStep, ...] = (
    StrangerInstallStep("SIS-01", "Discover package on PyPI", "pip index versions venruk", manual_signoff=True),
    StrangerInstallStep("SIS-02", "Install from PyPI", "pip install venruk", "pyproject.toml"),
    StrangerInstallStep("SIS-03", "Install with uv", "uv pip install venruk", "docs/engineering/PACKAGING.md"),
    StrangerInstallStep("SIS-04", "Bootstrap via install.sh", "./install.sh", "install.sh"),
    StrangerInstallStep("SIS-05", "CLI smoke test", "venruk --help", "src/venruk/cli/app.py"),
    StrangerInstallStep("SIS-06", "First scan without founder", "venruk scan .", manual_signoff=True),
    StrangerInstallStep("SIS-07", "Day-One journey doc", None, "docs/PRODUCTION_READINESS/07_DAY_ONE_CUSTOMER_JOURNEY.md"),
)


def _read_pyproject(project_root: Path) -> dict[str, Any]:
    path = project_root / "pyproject.toml"
    if not path.is_file():
        msg = "pyproject.toml missing"
        raise FileNotFoundError(msg)
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _packaging_state(project_root: Path) -> dict[str, Any]:
    project = _read_pyproject(project_root).get("project", {})
    version = str(project.get("version", ""))
    classifiers = [str(item) for item in project.get("classifiers", [])]
    dev_status = next((item for item in classifiers if item.startswith("Development Status ::")), "")
    return {
        "package_name": str(project.get("name", "")),
        "current_version": version,
        "target_version": GA_VERSION,
        "version_ga_ready": version == GA_VERSION,
        "current_classifier": dev_status,
        "target_classifier": GA_CLASSIFIER,
        "classifier_ga_ready": dev_status == GA_CLASSIFIER,
        "still_alpha": dev_status == ALPHA_CLASSIFIER,
        "requires_python": str(project.get("requires-python", "")),
    }


def stranger_install_manifest() -> dict[str, Any]:
    return {
        "schema": "stranger-install/1.0",
        "mission": "Stranger installs and reaches first value without founder intervention",
        "steps": [asdict(step) for step in STRANGER_INSTALL_STEPS],
        "manual_signoff_steps": sum(1 for step in STRANGER_INSTALL_STEPS if step.manual_signoff),
    }


def verify_packaging_proof(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    rows: list[dict[str, Any]] = []
    for check in PACKAGING_PROOF_CHECKS:
        present = (root / check.evidence_path).exists()
        rows.append({**asdict(check), "present": present})
    passed = sum(1 for row in rows if row["present"])
    total = len(rows)
    return {
        "checks": rows,
        "passed": passed,
        "total": total,
        "all_pass": passed == total,
    }


def verify_stranger_install_evidence(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    rows: list[dict[str, Any]] = []
    for step in STRANGER_INSTALL_STEPS:
        if step.manual_signoff:
            rows.append(
                {
                    **asdict(step),
                    "automated": False,
                    "present": None,
                    "status": "manual_signoff_required",
                }
            )
            continue
        assert step.evidence_path is not None
        present = (root / step.evidence_path).exists()
        rows.append(
            {
                **asdict(step),
                "automated": True,
                "present": present,
                "status": "verified" if present else "missing_evidence",
            }
        )
    automated = [row for row in rows if row["automated"]]
    automated_passed = sum(1 for row in automated if row["present"])
    return {
        "steps": rows,
        "automated_total": len(automated),
        "automated_passed": automated_passed,
        "automated_all_pass": automated_passed == len(automated),
        "manual_signoff_total": sum(1 for row in rows if not row["automated"]),
    }


def assess_pypi_packaging_gate(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    state = _packaging_state(root)
    proof = verify_packaging_proof(root)
    stranger = verify_stranger_install_evidence(root)
    packaging_proof_gate_pass = proof["all_pass"] and stranger["automated_all_pass"]
    pypi_ga_ready = (
        state["classifier_ga_ready"]
        and state["version_ga_ready"]
        and packaging_proof_gate_pass
    )
    return {
        "schema": "pypi-packaging-gate/1.0",
        "gap_id": "G-10",
        "policy_path": PACKAGING_POLICY,
        "packaging_state": state,
        "packaging_proof": proof,
        "stranger_install": stranger,
        "stranger_install_manifest": stranger_install_manifest(),
        "packaging_proof_gate_pass": packaging_proof_gate_pass,
        "pypi_ga_ready": pypi_ga_ready,
        "note": "Classifier/version bump to GA targets occurs at release cut, not in proof gate",
    }
