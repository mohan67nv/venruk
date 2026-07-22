"""Developer Delight Runtime (§77 §73) — composition entry for PC-01 + PC-02.

The Runtime is the single product entry for delight experiences. It:
  * resolves enterprise policy (§72) — which experiences/humor are allowed;
  * delegates to DelightEngines (roast/compliment/wrapped/celebrate),
    Identity (achievements), and Voice (story/executive) facades;
  * never bypasses the guardrail pipeline (enforced inside each engine).

Feature flag: ``product.delight``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from venruk.app.core_coordinator import PlatformCoreCoordinator
    from venruk.workspace.models import EngineeringWorkspace


@dataclass(frozen=True)
class DelightPolicy:
    """Enterprise policy for delight experiences (DDE §71–72)."""

    humor_allowed: bool = True
    disabled_experiences: frozenset[str] = frozenset()

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> DelightPolicy:
        data = data or {}
        return cls(
            humor_allowed=bool(data.get("humor_allowed", True)),
            disabled_experiences=frozenset(data.get("disabled_experiences", ())),
        )


class DelightRuntime:
    """DDE Runtime coordinator (composition of PC-01 + PC-02)."""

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
        from venruk.product.delight.engines import DelightEngines

        self._engines = DelightEngines()

    def generate(
        self,
        workspace: EngineeringWorkspace,
        kind: str,
        *,
        policy: DelightPolicy | None = None,
    ) -> dict[str, Any]:
        """Generate any delight experience by kind, honoring enterprise policy."""
        policy = policy or DelightPolicy()
        policy_kwargs = {
            "disabled": policy.disabled_experiences,
            "humor_allowed": policy.humor_allowed,
        }
        dispatch = {
            "roast": self._engines.roast,
            "compliment": self._engines.compliment,
            "wrapped": self._engines.wrapped,
            "celebrate": self._engines.celebrate,
            "celebration": self._engines.celebrate,
        }
        if kind in dispatch:
            return dispatch[kind](workspace, **policy_kwargs).to_dict()
        if kind == "achievement":
            from venruk.product.identity import get_identity_service

            achievements = get_identity_service(project_root=self._root).achievements(workspace)
            return {"kind": "achievement", "achievements": list(achievements), "schema": "dde-experience/1.0"}
        if kind in {"story", "headline", "wrapped_story"}:
            from venruk.product.voice import get_narrative_engine

            narrative = get_narrative_engine(project_root=self._root).narrative(
                workspace,
                kind="story" if kind == "wrapped_story" else kind,
                tone="playful",
                disabled_experiences=policy.disabled_experiences,
                humor_allowed=policy.humor_allowed,
            )
            return {"kind": kind, **narrative.to_dict(), "schema": "dde-experience/1.0"}
        raise ValueError(f"Unknown delight experience: {kind}")

    @property
    def core_coordinator(self) -> PlatformCoreCoordinator:
        return self._core


_runtime: DelightRuntime | None = None


def get_delight_runtime(*, project_root: Path | str | None = None) -> DelightRuntime:
    global _runtime
    if _runtime is None or project_root is not None:
        _runtime = DelightRuntime(project_root=project_root)
    return _runtime


def reset_delight_runtime() -> None:
    global _runtime
    _runtime = None
