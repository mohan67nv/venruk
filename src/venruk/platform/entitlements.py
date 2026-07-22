"""Venruk entitlements manifest — single source loaded from entitlements_manifest.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Any


class EntitlementError(Exception):
    """Raised when a tenant lacks entitlement for a metered feature."""

    def __init__(self, feature: str, tier: str, detail: str) -> None:
        self.feature = feature
        self.tier = tier
        self.detail = detail
        super().__init__(detail)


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
    raw = (
        resources.files("venruk.platform")
        .joinpath("entitlements_manifest.json")
        .read_text(encoding="utf-8")
    )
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
    return {tier: _parse_tier_entitlements(spec) for tier, spec in manifest["tiers"].items()}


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


def feature_allowed(tier: str, feature: str) -> bool:
    """Return True when boolean entitlement is granted for tier."""
    entitlements = get_tier_entitlements(tier)
    value = entitlements.get(feature)
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value != 0
    return bool(value)


def ai_ask_monthly_limit(tier: str) -> int:
    return get_tier_entitlements(tier).ai_ask_monthly


def assert_feature_allowed(tier: str, feature: str) -> None:
    if feature_allowed(tier, feature):
        return
    raise EntitlementError(
        feature=feature,
        tier=tier,
        detail=f"Feature '{feature}' is not available on tier '{tier}'.",
    )


def assert_ai_ask_allowed(tier: str, *, monthly_usage: int) -> None:
    assert_feature_allowed(tier, "venruk_ai")
    limit = ai_ask_monthly_limit(tier)
    if limit < 0:
        return
    if monthly_usage >= limit:
        raise EntitlementError(
            feature="ai_ask_monthly",
            tier=tier,
            detail=f"Monthly Venruk AI quota exceeded ({monthly_usage}/{limit}).",
        )


def assert_github_app_allowed(tier: str) -> None:
    """PR-01 GitHub App requires fix_pr_create entitlement (P-08 B2-9)."""
    assert_feature_allowed(tier, "fix_pr_create")


def assert_mcp_tool_allowed(tier: str, tool_name: str) -> None:
    """MCP invoke_tool tier gate — health probe always allowed (INTEL-B2-9)."""
    if tool_name == "venruk_health":
        return
    assert_feature_allowed(tier, "graph_intel")


def enforcement_matrix() -> dict[str, dict[str, Any]]:
    """Document tier enforcement for metered features (H-12 / GA gate)."""
    table = tier_entitlements_table()
    features = (
        "venruk_ai",
        "ai_ask_monthly",
        "execution",
        "knowledge_publishing",
        "fix_pr_create",
        "graph_intel",
        "watch_sse",
    )
    matrix: dict[str, dict[str, Any]] = {}
    for feature in features:
        matrix[feature] = {tier: table[tier].get(feature) for tier in sorted(table)}
    matrix["metered_jobs"] = {
        "fleet.scan": "execution",
        "workspace.build": "execution",
        "learning.snapshot": "knowledge_publishing",
    }
    return matrix
