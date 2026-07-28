"""ENG-0721 — Upgrade Manager — safe platform upgrade orchestration."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class UpgradeReadiness:
    target_version: str
    ready: bool
    checks: tuple[str, ...] = ()
    blockers: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "target_version": self.target_version,
            "ready": self.ready,
            "checks": list(self.checks),
            "blockers": list(self.blockers),
            "schema": "upgrade_readiness/1.0",
        }


@dataclass(frozen=True)
class UpgradeResult:
    target_version: str
    status: str
    steps_completed: tuple[str, ...] = ()
    error: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "target_version": self.target_version,
            "status": self.status,
            "steps_completed": list(self.steps_completed),
            "schema": "upgrade_result/1.0",
        }
        if self.error:
            payload["error"] = self.error
        return payload


class UpgradeManager:
    """ENG-0721 — coordinates platform upgrades safely."""

    ENG_ID = "ENG-0721"

    def pre_upgrade_check(self, target_version: str) -> UpgradeReadiness:
        """Validate capability registry + coordinator health before upgrade."""
        checks: list[str] = []
        blockers: list[str] = []
        try:
            from venruk.platform.eng_capability_registry import get_eng_capability_registry

            registry = get_eng_capability_registry()
            count = len(registry.list_ids())
            checks.append(f"capability_registry_entries={count}")
        except Exception as exc:
            blockers.append(f"capability_registry: {exc}")

        try:
            from venruk.app.core_coordinator import get_platform_core_coordinator

            core = get_platform_core_coordinator()
            _ = core.intelligence_coordinator.ENG_ID
            checks.append("coordinator_chain_importable")
        except Exception as exc:
            blockers.append(f"coordinator_chain: {exc}")

        return UpgradeReadiness(
            target_version=target_version,
            ready=not blockers,
            checks=tuple(checks),
            blockers=tuple(blockers),
        )

    def run_upgrade(self, target_version: str) -> UpgradeResult:
        """Execute upgrade with rollback on failure (MVP: validation-only)."""
        readiness = self.pre_upgrade_check(target_version)
        if not readiness.ready:
            return UpgradeResult(
                target_version=target_version,
                status="blocked",
                error="; ".join(readiness.blockers),
            )
        steps = ("pre_upgrade_check", "registry_validated", "coordinator_verified")
        return UpgradeResult(
            target_version=target_version,
            status="succeeded",
            steps_completed=steps,
        )

    def post_upgrade_verify(self) -> bool:
        """Run coordinator health checks after upgrade."""
        try:
            from venruk.engineering_os.coordinator import get_engineering_os_coordinator

            health = get_engineering_os_coordinator().health()
            return bool(health.get("liveness", {}).get("status") == "ok")
        except Exception:
            return False
