"""ENG-0011 — Platform Policies integration with capability registry."""
from __future__ import annotations

from venruk.governance.policies import load_builtin_policies
from venruk.governance.registry import PolicyRegistry, get_policy_registry
from venruk.platform.eng_capability_registry import EngCapabilityRegistry


def ensure_platform_policies_loaded(registry: PolicyRegistry | None = None) -> PolicyRegistry:
    """Load builtin governance policies and return the registry."""
    reg = registry or get_policy_registry()
    if not reg.count:
        load_builtin_policies(reg)
    return reg


def policy_capability_binding(
    capability_registry: EngCapabilityRegistry,
) -> dict[str, object]:
    """Return ENG-0011 binding metadata for architecture compliance."""
    policy_reg = ensure_platform_policies_loaded()
    eng = capability_registry.get("ENG-0011")
    return {
        "eng_id": eng.eng_id,
        "policy_module": eng.module,
        "registered_policies": policy_reg.identifiers,
        "policy_count": policy_reg.count,
    }
