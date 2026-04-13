"""Policy registry — dynamic registration for enterprise policy packs."""
from __future__ import annotations

from venruk.governance.base import EngineeringPolicy
from venruk.governance.models import PolicyMetadata
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class PolicyRegistry:
    def __init__(self) -> None:
        self._policies: dict[str, EngineeringPolicy] = {}

    def register(self, policy: EngineeringPolicy) -> None:
        meta = policy.metadata
        if meta.identifier in self._policies:
            logger.warning("policy_override", policy_id=meta.identifier)
        self._policies[meta.identifier] = policy
        logger.debug("policy_registered", policy_id=meta.identifier, category=meta.category.value)

    def get(self, identifier: str) -> EngineeringPolicy:
        if identifier not in self._policies:
            raise KeyError(f"Policy {identifier!r} not registered")
        return self._policies[identifier]

    def all_policies(self) -> tuple[EngineeringPolicy, ...]:
        return tuple(self._policies.values())

    @property
    def identifiers(self) -> list[str]:
        return sorted(self._policies.keys())

    @property
    def count(self) -> int:
        return len(self._policies)

    def metadata_list(self) -> list[PolicyMetadata]:
        return [p.metadata for p in self._policies.values()]

    def clear(self) -> None:
        self._policies.clear()


_global_registry: PolicyRegistry | None = None


def get_policy_registry() -> PolicyRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = PolicyRegistry()
    return _global_registry


def reset_policy_registry() -> None:
    global _global_registry
    _global_registry = None
