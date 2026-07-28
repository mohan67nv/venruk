"""ENG-0714 — Feature Flags Runtime (Sprint 6)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

# Paths gated when flags are off (V-10).
_GATED_PREFIXES: dict[str, tuple[str, ...]] = {
    "intelligence_evolution": ("venruk.intelligence.evolution",),
    "autonomous_execution": ("venruk.autonomous.",),
    "gen6_experimental": ("venruk.intelligence.evolution.",),
}


@dataclass(frozen=True)
class FeatureFlagState:
    flag: str
    enabled: bool
    source: str

    def to_dict(self) -> dict[str, Any]:
        return {"flag": self.flag, "enabled": self.enabled, "source": self.source}


class FeatureFlagsRuntime:
    """Gate Gen6+/experimental paths — env override supported for dogfood."""

    DEFAULTS: dict[str, bool] = {
        "intelligence_evolution": False,
        "autonomous_execution": False,
        "gen6_experimental": False,
        "gen6_analytics": False,
        "gen6_widget_sdk": False,
        "gen6_ide_integration": False,
        "gen6_cluster_runtime": False,
        "gen6_capability_packs": False,
        "gen7_slack_teams_renderer": False,
        "gen7_wallboard_renderer": False,
        "gen8_mobile_renderer": False,
        "os_command_bus": True,
    }

    def is_enabled(self, flag: str, *, tenant_id: str = "default") -> bool:
        env_key = f"VENRUK_FF_{flag.upper()}"
        env_val = os.environ.get(env_key)
        if env_val is not None:
            return env_val.lower() in {"1", "true", "yes", "on"}
        tenant_key = f"VENRUK_FF_{tenant_id.upper()}_{flag.upper()}"
        tenant_val = os.environ.get(tenant_key)
        if tenant_val is not None:
            return tenant_val.lower() in {"1", "true", "yes", "on"}
        return self.DEFAULTS.get(flag, False)

    def evaluate(self, flag: str, *, tenant_id: str = "default") -> FeatureFlagState:
        enabled = self.is_enabled(flag, tenant_id=tenant_id)
        source = "env" if os.environ.get(f"VENRUK_FF_{flag.upper()}") else "default"
        return FeatureFlagState(flag=flag, enabled=enabled, source=source)

    def assert_path_allowed(self, module_path: str) -> None:
        """Raise PermissionError when a gated module is accessed with flag off."""
        for flag, prefixes in _GATED_PREFIXES.items():
            if not self.is_enabled(flag):
                for prefix in prefixes:
                    if module_path.startswith(prefix):
                        raise PermissionError(
                            f"Feature flag '{flag}' is disabled — cannot access {module_path}"
                        )

    def snapshot(self) -> dict[str, Any]:
        return {
            "schema": "feature_flags/1.0",
            "flags": [self.evaluate(name).to_dict() for name in sorted(self.DEFAULTS)],
        }
