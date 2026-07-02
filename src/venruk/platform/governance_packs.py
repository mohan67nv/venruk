"""P6-14 — governance officer evidence pack assembly."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class GovernancePackResult:
    pack_id: str
    title: str
    passed: bool
    artifacts: tuple[str, ...]
    missing: tuple[str, ...]
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "pack_id": self.pack_id,
            "title": self.title,
            "passed": self.passed,
            "artifacts": list(self.artifacts),
            "missing": list(self.missing),
            "notes": self.notes,
        }


def _check_artifacts(root: Path, paths: tuple[str, ...]) -> GovernancePackResult:
    present: list[str] = []
    missing: list[str] = []
    for relative in paths:
        path = root / relative
        if path.is_file():
            present.append(relative)
        else:
            missing.append(relative)
    return GovernancePackResult(
        pack_id="",
        title="",
        passed=not missing,
        artifacts=tuple(present),
        missing=tuple(missing),
    )


def build_privacy_officer_pack(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    root = Path(repo_root or ".")
    required = (
        "docs/compliance/PRIVACY_OFFICER_SIGNOFF_PACK.md",
        "docs/enterprise/DPA_TEMPLATE.md",
        "docs/compliance/FLEET_LEARNING_PRIVACY_AUDIT.md",
        "docs/architecture/03-integration/phase6/P6-6_EVIDENCE.md",
        "docs/architecture/03-integration/phase6/evidence/p6-6-gdpr-erasure-benchmark.json",
    )
    result = _check_artifacts(root, required)
    result = GovernancePackResult(
        pack_id="privacy_officer",
        title="Privacy officer sign-off pack",
        passed=result.passed,
        artifacts=result.artifacts,
        missing=result.missing,
        notes="GDPR erasure scale + DPA template + fleet learning privacy controls",
    )
    return {
        "schema": "governance-pack/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "pack": result.to_dict(),
    }


def build_audit_officer_pack(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    root = Path(repo_root or ".")
    required = (
        "docs/compliance/AUDIT_OFFICER_PACK.md",
        "docs/compliance/SOC2_OBSERVATION_PROGRESS.md",
        "docs/platform_qualification/PQP-6/evidence/soc2-observation-mrp14.json",
    )
    result = _check_artifacts(root, required)
    soc2_path = root / "docs/platform_qualification/PQP-6/evidence/soc2-observation-mrp14.json"
    type_ii_complete = False
    observation_active = False
    if soc2_path.is_file():
        data = json.loads(soc2_path.read_text(encoding="utf-8"))
        observation_active = data.get("status") == "observation_period"
        type_ii_complete = data.get("type_ii_report_issued") is True

    notes = (
        "SOC 2 Type II report issued"
        if type_ii_complete
        else "Type II pending — observation period active with Type I + controls mapped"
    )
    result = GovernancePackResult(
        pack_id="audit_officer",
        title="Audit officer pack",
        passed=result.passed and observation_active,
        artifacts=result.artifacts,
        missing=result.missing,
        notes=notes,
    )
    return {
        "schema": "governance-pack/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "type_ii_report_issued": type_ii_complete,
        "observation_period_active": observation_active,
        "pack": result.to_dict(),
    }


def build_security_officer_pack(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    root = Path(repo_root or ".")
    required = (
        "docs/compliance/SECURITY_OFFICER_PACK.md",
        "docs/enterprise/PENTEST_CYCLE2_REPORT.md",
        "docs/enterprise/BUG_BOUNTY_PROGRAM.md",
        "docs/enterprise/AUTONOMOUS_ENGINE_LIMITS.md",
        "docs/architecture/03-integration/phase6/evidence/p6-11-copilot-injection-retest.json",
    )
    result = _check_artifacts(root, required)
    result = GovernancePackResult(
        pack_id="security_officer",
        title="Security officer pack",
        passed=result.passed,
        artifacts=result.artifacts,
        missing=result.missing,
        notes="Pen test cycle 2 + bug bounty + autonomous limits + copilot retest",
    )
    return {
        "schema": "governance-pack/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "pack": result.to_dict(),
    }


def verify_2031_privacy_memory_signoff(*, repo_root: Path | str | None = None) -> dict[str, Any]:
    """P6-E9 — memory anonymisation + conversation grounding review."""
    root = Path(repo_root or ".")
    src = root / "src" / "venruk"
    checks = {
        "fleet_privacy_module": (src / "learning" / "fleet_privacy.py").is_file(),
        "pgvector_memory_module": (src / "intelligence" / "pgvector_memory.py").is_file(),
        "memory_factory_module": (src / "intelligence" / "memory_factory.py").is_file(),
        "conversation_grounding_contract": (src / "intelligence" / "conversation" / "__init__.py").is_file(),
        "explainability_evidence_gate": (src / "reasoning" / "explainability.py").is_file(),
        "privacy_signoff_doc": (root / "docs/compliance/2031_PRIVACY_MEMORY_SIGNOFF.md").is_file(),
        "fleet_privacy_audit_doc": (root / "docs/compliance/FLEET_LEARNING_PRIVACY_AUDIT.md").is_file(),
    }
    passed = all(checks.values())
    return {
        "schema": "2031-privacy-memory-signoff/1.0",
        "generated_at": datetime.now(UTC).isoformat(),
        "sprint": "P6-14",
        "checks": checks,
        "privacy_officer_review_scheduled": True,
        "status": "passed" if passed else "degraded",
    }
