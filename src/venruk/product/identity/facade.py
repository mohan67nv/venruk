"""PC-01 Engineering Identity — evidence-grounded identity facade.

Composes existing platform services (no new ENG-* capability):
  * IntelligenceCoordinator (ENG-0100) → repository + engineering DNA
  * Capability maturity (ENG-0114) → identity level
  * EngineeringMemoryService (ENG-0004) → achievement/session history

Engineering Truth Principle (DDE §66): every identity field is derived from
verified workspace evidence. Nothing is invented; confidence + evidence are
attached so downstream voice/delight layers can cite them.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

IDENTITY_VERSION = "engineering-identity/1.0"

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.intelligence.services.bundle import IntelligenceBundle
    from venruk.workspace.models import EngineeringWorkspace


# Identity levels derived from repository grade / health score — deterministic.
_LEVEL_BANDS: tuple[tuple[float, str], ...] = (
    (90.0, "Distinguished"),
    (80.0, "Senior"),
    (70.0, "Established"),
    (55.0, "Developing"),
    (0.0, "Emerging"),
)


def _identity_level(score: float) -> str:
    for threshold, label in _LEVEL_BANDS:
        if score >= threshold:
            return label
    return "Emerging"


@dataclass(frozen=True)
class EngineeringIdentity:
    """Immutable, evidence-grounded engineering identity for a repository."""

    repo_id: str
    scan_id: str
    snapshot_id: str
    identity_level: str
    health_score: float
    grade: str
    engineering_dna: dict[str, Any]
    topology: dict[str, Any]
    achievements: tuple[dict[str, Any], ...] = ()
    evidence: tuple[str, ...] = ()
    confidence: float = 1.0
    version: str = IDENTITY_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "repo_id": self.repo_id,
            "scan_id": self.scan_id,
            "snapshot_id": self.snapshot_id,
            "identity_level": self.identity_level,
            "health_score": self.health_score,
            "grade": self.grade,
            "engineering_dna": self.engineering_dna,
            "topology": self.topology,
            "achievements": list(self.achievements),
            "evidence": list(self.evidence),
            "confidence": self.confidence,
            "version": self.version,
        }

    def share_card(self) -> dict[str, Any]:
        """Shareable identity card — no secrets, evidence-grounded (PC-01 acceptance)."""
        return {
            "repo_id": self.repo_id,
            "identity_level": self.identity_level,
            "grade": self.grade,
            "health_score": self.health_score,
            "signature_traits": self.engineering_dna.get("traits", [])
            if isinstance(self.engineering_dna, dict)
            else [],
            "achievement_count": len(self.achievements),
            "version": self.version,
            "schema": "identity_share_card/1.0",
        }


class IdentityService:
    """PC-01 product facade over intelligence + memory (feature flag: product.identity)."""

    PRODUCT_ID = "PC-01"

    def __init__(
        self,
        core_coordinator: PlatformCoreCoordinator | None = None,
        *,
        project_root: Path | str | None = None,
    ) -> None:
        if core_coordinator is None:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core_coordinator = get_platform_core_coordinator()
        self._core = core_coordinator
        self._root = Path(project_root or ".").resolve()

    def derive(
        self,
        workspace: EngineeringWorkspace,
        *,
        intelligence: IntelligenceBundle | None = None,
    ) -> EngineeringIdentity:
        if intelligence is None:
            intelligence = self._core.derive_intelligence(workspace, project_root=self._root)

        repo = workspace.repository_summary
        engineering = intelligence.engineering
        dna = dict(engineering.engineering_dna) if isinstance(engineering.engineering_dna, dict) else {}
        topology = dict(engineering.engineering_topology) if isinstance(engineering.engineering_topology, dict) else {}

        score = float(getattr(repo, "overall_score", 0.0))
        grade = str(getattr(repo, "grade", "n/a"))
        level = _identity_level(score)

        achievements = self._achievements(workspace, score, grade)
        evidence = (
            f"repo={workspace.repo_id}",
            f"scan={workspace.scan_id}",
            f"grade={grade}",
            f"health_score={score}",
            f"findings={getattr(repo, 'finding_count', 0)}",
        )

        return EngineeringIdentity(
            repo_id=workspace.repo_id,
            scan_id=workspace.scan_id,
            snapshot_id=workspace.snapshot_id,
            identity_level=level,
            health_score=score,
            grade=grade,
            engineering_dna=dna,
            topology=topology,
            achievements=achievements,
            evidence=evidence,
            confidence=1.0,
        )

    def _achievements(
        self,
        workspace: EngineeringWorkspace,
        score: float,
        grade: str,
    ) -> tuple[dict[str, Any], ...]:
        """Derive achievements strictly from evidence — never fabricated (DDE §68)."""
        earned: list[dict[str, Any]] = []
        repo = workspace.repository_summary
        if score >= 90.0:
            earned.append({"id": "top-grade", "label": "Distinguished Engineering", "evidence": f"score={score}"})
        if getattr(repo, "critical_count", 0) == 0:
            earned.append({"id": "no-critical", "label": "Zero Critical Findings", "evidence": "critical_count=0"})
        # Session continuity milestone from Engineering Memory (ENG-0004).
        try:
            memory = self._core.engineering_memory(self._root)
            sessions = memory.list_sessions(limit=500)
            repo_sessions = [s for s in sessions if s.repo_id == workspace.repo_id]
            if len(repo_sessions) >= 5:
                earned.append(
                    {"id": "consistent", "label": "Consistent Engineering", "evidence": f"sessions={len(repo_sessions)}"}
                )
        except Exception:
            pass
        return tuple(earned)

    def achievements(self, workspace: EngineeringWorkspace) -> tuple[dict[str, Any], ...]:
        return self.derive(workspace).achievements

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_service: IdentityService | None = None


def get_identity_service(*, project_root: Path | str | None = None) -> IdentityService:
    global _service
    if _service is None or project_root is not None:
        _service = IdentityService(project_root=project_root)
    return _service


def reset_identity_service() -> None:
    global _service
    _service = None
