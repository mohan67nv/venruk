"""Rule pack loader and discovery."""
from __future__ import annotations

import time
from typing import TYPE_CHECKING

from venruk.scanners.rulepack.registry import RulePackRegistry, get_rulepack_registry
from venruk.utils.logger import get_logger

if TYPE_CHECKING:
    from venruk.scanners.rulepack.models import RuleDefinition

logger = get_logger(__name__)

_LOADERS: list[object] = []


def register_pack_loader(loader: object) -> None:
    _LOADERS.append(loader)


class RulePackLoader:
    """Loads built-in and entry-point rule packs into the registry."""

    def __init__(self, registry: RulePackRegistry | None = None) -> None:
        self._registry = registry or get_rulepack_registry()
        self._loaded = False

    @property
    def registry(self) -> RulePackRegistry:
        return self._registry

    def discover_and_load(self, *, force: bool = False) -> int:
        if self._loaded and not force:
            return self._registry.total_rules
        start = time.perf_counter()
        from venruk.scanners.rulepack.packs import load_builtin_packs

        before = self._registry.total_rules
        load_builtin_packs(self._registry)
        loaded = self._registry.total_rules - before
        elapsed_ms = (time.perf_counter() - start) * 1000
        self._loaded = True
        logger.info(
            "rulepack_load_complete",
            packs=len(self._registry.pack_ids),
            rules=self._registry.total_rules,
            new_rules=loaded,
            elapsed_ms=round(elapsed_ms, 2),
        )
        return loaded

    def rules_for_language(self, language: str) -> list[RuleDefinition]:
        if not self._loaded:
            self.discover_and_load()
        return self._registry.rules_for_language(language)


def get_rulepack_loader() -> RulePackLoader:
    return RulePackLoader()
