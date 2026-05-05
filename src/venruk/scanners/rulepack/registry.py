"""Rule pack registry — discovery, registration, lookup."""
from __future__ import annotations

from venruk.scanners.rulepack.models import RuleDefinition, RulePackManifest
from venruk.scanners.rulepack.validator import validate_pack
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class RulePackRegistry:
    def __init__(self) -> None:
        self._manifests: dict[str, RulePackManifest] = {}
        self._rules: dict[str, list[RuleDefinition]] = {}
        self._by_language: dict[str, list[RuleDefinition]] = {}

    def register(
        self,
        manifest: RulePackManifest,
        rules: list[RuleDefinition],
        *,
        skip_validation: bool = False,
    ) -> None:
        errors = [] if skip_validation else validate_pack(manifest, rules)
        if errors:
            raise ValueError(
                f"Rule pack {manifest.pack_id} failed validation: {'; '.join(errors)}"
            )
        self._manifests[manifest.pack_id] = manifest
        self._rules[manifest.pack_id] = list(rules)
        for rule in rules:
            for lang in rule.metadata.languages:
                self._by_language.setdefault(lang, []).append(rule)
        logger.debug(
            "rulepack_registered",
            pack_id=manifest.pack_id,
            version=manifest.version,
            rules=len(rules),
        )

    def get_pack(self, pack_id: str) -> RulePackManifest:
        if pack_id not in self._manifests:
            raise KeyError(f"Rule pack {pack_id!r} not registered")
        return self._manifests[pack_id]

    def get_rules(self, pack_id: str) -> list[RuleDefinition]:
        return list(self._rules.get(pack_id, []))

    def rules_for_language(self, language: str) -> list[RuleDefinition]:
        return list(self._by_language.get(language, []))

    @property
    def pack_ids(self) -> list[str]:
        return sorted(self._manifests.keys())

    @property
    def total_rules(self) -> int:
        return sum(len(r) for r in self._rules.values())

    def clear(self) -> None:
        self._manifests.clear()
        self._rules.clear()
        self._by_language.clear()


_global_registry: RulePackRegistry | None = None


def get_rulepack_registry() -> RulePackRegistry:
    global _global_registry
    if _global_registry is None:
        _global_registry = RulePackRegistry()
    return _global_registry


def reset_rulepack_registry() -> None:
    global _global_registry
    _global_registry = None
