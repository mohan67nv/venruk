"""P-10 Wave 4 — release playbook manifest and PV-05 local/cloud sign-off."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

RELEASE_PLAYBOOK_DOC = "docs/PRODUCTION_READINESS/09_RELEASE_PLAYBOOK.md"


@dataclass(frozen=True)
class PlaybookPhase:
    phase_id: str
    title: str
    steps: tuple[str, ...]


@dataclass(frozen=True)
class ReleaseEvidenceCheck:
    check_id: str
    phase: str
    title: str
    evidence_path: str


@dataclass(frozen=True)
class Pv05UnityCheck:
    check_id: str
    title: str
    evidence_path: str


RELEASE_PLAYBOOK_PHASES: tuple[PlaybookPhase, ...] = (
    PlaybookPhase(
        "pre-release",
        "Pre Release",
        (
            "Code freeze",
            "Regression testing",
            "Documentation review",
            "Security review",
            "Performance validation",
            "Release candidate",
        ),
    ),
    PlaybookPhase(
        "release-day",
        "Release Day",
        ("Deploy", "Health check", "Smoke test", "Announcement", "Monitor"),
    ),
    PlaybookPhase(
        "post-release",
        "Post Release",
        ("Collect feedback", "Monitor errors", "Support customers", "Hotfix if necessary"),
    ),
    PlaybookPhase(
        "metrics",
        "Metrics",
        ("Crash rate", "Latency", "Active users", "Support tickets"),
    ),
)

RELEASE_EVIDENCE_CHECKS: tuple[ReleaseEvidenceCheck, ...] = (
    ReleaseEvidenceCheck("RB-01", "pre-release", "Release playbook doc", RELEASE_PLAYBOOK_DOC),
    ReleaseEvidenceCheck("RB-02", "pre-release", "Regression test gate paths", "scripts/ci/test-gate-paths.txt"),
    ReleaseEvidenceCheck("RB-03", "pre-release", "Security gate workflow", ".github/workflows/security-gate.yml"),
    ReleaseEvidenceCheck("RB-04", "pre-release", "Changelog", "CHANGELOG.md"),
    ReleaseEvidenceCheck("RB-05", "pre-release", "GA checklist module", "src/venruk/product/launch/ga_checklist.py"),
    ReleaseEvidenceCheck("RB-06", "pre-release", "Visual regression gate", "scripts/ci/check_visual_regression_gate.py"),
    ReleaseEvidenceCheck("RB-07", "pre-release", "PyPI packaging gate", "scripts/ci/check_pypi_packaging_gate.py"),
    ReleaseEvidenceCheck("RB-08", "release-day", "Production release workflow", ".github/workflows/production-release.yml"),
    ReleaseEvidenceCheck("RB-09", "release-day", "Helm deploy chart", "deploy/helm/venruk/Chart.yaml"),
    ReleaseEvidenceCheck("RB-10", "release-day", "Observability pack", "deploy/observability/README.md"),
    ReleaseEvidenceCheck("RB-11", "release-day", "Backup restore drill", "scripts/backup/run_restore_drill.sh"),
    ReleaseEvidenceCheck("RB-12", "post-release", "Trust center", "docs/enterprise/TRUST_CENTER.md"),
)

PV05_LOCAL_CLOUD_CHECKS: tuple[Pv05UnityCheck, ...] = (
    Pv05UnityCheck("PV-05-01", "Deployment profile enum", "src/venruk/app/deployment_profile.py"),
    Pv05UnityCheck("PV-05-02", "Core config profile wiring", "src/venruk/core/config.py"),
    Pv05UnityCheck("PV-05-03", "SaaS control plane", "src/venruk/saas/control_plane.py"),
    Pv05UnityCheck("PV-05-04", "On-prem parity verifier", "src/venruk/platform/onprem_parity.py"),
    Pv05UnityCheck("PV-05-05", "Air-gap bundle builder", "scripts/release/build_airgap_bundle.sh"),
    Pv05UnityCheck("PV-05-06", "Cloud Helm chart", "deploy/helm/venruk/Chart.yaml"),
    Pv05UnityCheck("PV-05-07", "Shared CLI entrypoint", "src/venruk/cli/app.py"),
    Pv05UnityCheck("PV-05-08", "Unified release pipeline", ".github/workflows/production-release.yml"),
)

MANUAL_RELEASE_SIGNOFFS: tuple[str, ...] = (
    "code_freeze",
    "announcement",
    "hypercare_rotation",
    "pilot_graduation",
)


def release_playbook_manifest() -> dict[str, Any]:
    return {
        "schema": "release-playbook/1.0",
        "source_doc": RELEASE_PLAYBOOK_DOC,
        "phases": [
            {"phase_id": phase.phase_id, "title": phase.title, "steps": list(phase.steps)}
            for phase in RELEASE_PLAYBOOK_PHASES
        ],
        "manual_signoffs": list(MANUAL_RELEASE_SIGNOFFS),
    }


def _assess_path_checks(project_root: Path, rows: list[dict[str, Any]]) -> dict[str, Any]:
    passed = sum(1 for row in rows if row["present"])
    total = len(rows)
    return {
        "checks": rows,
        "passed": passed,
        "total": total,
        "all_pass": passed == total,
    }


def verify_release_playbook_evidence(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    rows = [
        {**asdict(check), "present": (root / check.evidence_path).exists()}
        for check in RELEASE_EVIDENCE_CHECKS
    ]
    return _assess_path_checks(root, rows)


def assess_pv05_local_cloud_unity(project_root: Path | str) -> dict[str, Any]:
    root = Path(project_root).resolve()
    rows = [
        {**asdict(check), "present": (root / check.evidence_path).exists()}
        for check in PV05_LOCAL_CLOUD_CHECKS
    ]
    result = _assess_path_checks(root, rows)
    return {
        **result,
        "pv05_signoff_ready": result["all_pass"],
        "unity_principle": "Same CLI/App behavior in air-gap (BYO LLM) and SaaS; profile flag only",
    }


def assess_release_playbook_gate(project_root: Path | str) -> dict[str, Any]:
    playbook = verify_release_playbook_evidence(project_root)
    pv05 = assess_pv05_local_cloud_unity(project_root)
    release_playbook_gate_pass = playbook["all_pass"] and pv05["pv05_signoff_ready"]
    return {
        "schema": "release-playbook-gate/1.0",
        "manifest": release_playbook_manifest(),
        "playbook_evidence": playbook,
        "pv05_local_cloud": pv05,
        "release_playbook_gate_pass": release_playbook_gate_pass,
        "ga_release_ready": False,
        "manual_signoffs_remaining": len(MANUAL_RELEASE_SIGNOFFS),
        "note": "Automated evidence only; GA release cut requires manual playbook sign-offs",
    }
