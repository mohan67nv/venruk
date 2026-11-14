"""Venruk entitlements manifest — single source loaded from entitlements_manifest.json."""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TierEntitlements:
    billing_tier: str
    repos_max: int | None
    ai_ask_monthly: int
    face_modes_max: int
    adaptive_composition: bool
    venruk_ai: bool
    execution: bool
    knowledge_publishing: bool
    fix_pr_create: bool
    graph_intel: bool
    org_learning_scope: str
    watch_repos_max: int | None
    watch_sse: bool

    def get(self, key: str) -> bool | int | str | None:
        return getattr(self, key, None)

    def to_dict(self) -> dict[str, Any]:
        return {
            "billing_tier": self.billing_tier,
            "repos_max": self.repos_max,
            "ai_ask_monthly": self.ai_ask_monthly,
            "face_modes_max": self.face_modes_max,
            "adaptive_composition": self.adaptive_composition,
            "venruk_ai": self.venruk_ai,
            "execution": self.execution,
            "knowledge_publishing": self.knowledge_publishing,
            "fix_pr_create": self.fix_pr_create,
            "graph_intel": self.graph_intel,
            "org_learning_scope": self.org_learning_scope,
            "watch_repos_max": self.watch_repos_max,
            "watch_sse": self.watch_sse,
        }


def _manifest_path() -> Path:
    return Path(__file__).with_name("entitlements_manifest.json")


@lru_cache(maxsize=1)
def load_manifest() -> dict[str, Any]:
    path = _manifest_path()
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    raw = resources.files("venruk.platform").joinpath("entitlements_manifest.json").read_text(encoding="utf-8")
    return json.loads(raw)


def _parse_tier_entitlements(raw: dict[str, Any]) -> TierEntitlements:
    return TierEntitlements(
        billing_tier=str(raw["billing_tier"]),
        repos_max=raw.get("repos_max"),
        ai_ask_monthly=int(raw["ai_ask_monthly"]),
        face_modes_max=int(raw["face_modes_max"]),
        adaptive_composition=bool(raw["adaptive_composition"]),
        venruk_ai=bool(raw["venruk_ai"]),
        execution=bool(raw["execution"]),
        knowledge_publishing=bool(raw["knowledge_publishing"]),
        fix_pr_create=bool(raw["fix_pr_create"]),
        graph_intel=bool(raw["graph_intel"]),
        org_learning_scope=str(raw["org_learning_scope"]),
        watch_repos_max=raw.get("watch_repos_max"),
        watch_sse=bool(raw["watch_sse"]),
    )


@lru_cache(maxsize=1)
def tier_entitlements_table() -> dict[str, TierEntitlements]:
    manifest = load_manifest()
    return {
        tier: _parse_tier_entitlements(spec)
        for tier, spec in manifest["tiers"].items()
    }


def get_tier_entitlements(tier: str) -> TierEntitlements:
    key = str(getattr(tier, "value", tier)).lower()
    table = tier_entitlements_table()
    if key in table:
        return table[key]
    if key == "trial":
        return table["pro"]
    return table.get("free", table["community"])


def trial_days() -> int:
    return int(load_manifest().get("trial_days", 21))


def managed_ai_ops_from_manifest() -> dict[str, int]:
    table = tier_entitlements_table()
    return {name: ent.ai_ask_monthly for name, ent in table.items()}


def adaptive_composition_tiers_from_manifest() -> frozenset[str]:
    table = tier_entitlements_table()
    return frozenset(name for name, ent in table.items() if ent.adaptive_composition)


def face_modes_max_for_tier(tier: str) -> int:
    return get_tier_entitlements(tier).face_modes_max


def sidebar_gate_key(platform_id: str, item_id: str) -> str:
    return f"{platform_id}:{item_id}"


def sidebar_entitlement_for_item(platform_id: str, item_id: str) -> str | None:
    manifest = load_manifest()
    gates: dict[str, str] = manifest.get("sidebar_gates", {})
    return gates.get(sidebar_gate_key(platform_id, item_id))
