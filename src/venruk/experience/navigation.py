"""ENG-0309 — Workspace Navigation model (Sprint 4)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlencode

from venruk.platform.composition import FACE_MODE_IDS, MODE_TO_VIEW_KIND
from venruk.platform.tier_gate import TenantConfig, Tier, TierFeatureGate

_TIER_ORDER = {
    Tier.COMMUNITY.value: 0,
    Tier.FREE.value: 0,
    Tier.PRO.value: 1,
    Tier.TEAM.value: 2,
    Tier.BUSINESS.value: 3,
    Tier.ENTERPRISE.value: 4,
}

_2031_MODES: tuple[dict[str, str], ...] = (
    {"id": "engineering", "label": "Engineering", "tier": "free", "view_kind": "engineering"},
    {"id": "executive", "label": "Executive", "tier": "free", "view_kind": "executive"},
    {"id": "security", "label": "Security", "tier": "free", "view_kind": "security"},
    {"id": "platform", "label": "Platform", "tier": "free", "view_kind": "platform"},
    {"id": "fleet", "label": "Fleet", "tier": "free", "view_kind": "fleet"},
    {"id": "repository", "label": "Repository", "tier": "free", "view_kind": "repository"},
    {"id": "compliance", "label": "Compliance", "tier": "free", "view_kind": "compliance"},
    {"id": "trends", "label": "Trends", "tier": "free", "view_kind": "trends"},
    {"id": "benchmarks", "label": "Benchmarks", "tier": "free", "view_kind": "benchmarks"},
    {"id": "provenance", "label": "Provenance", "tier": "business", "view_kind": "engineering"},
    {"id": "remediation", "label": "Remediation", "tier": "business", "view_kind": "engineering"},
    {"id": "threats", "label": "Threats", "tier": "team", "view_kind": "security"},
    {"id": "memory", "label": "Memory", "tier": "team", "view_kind": "engineering"},
    {"id": "organization", "label": "Organisation", "tier": "team", "view_kind": "platform"},
    {"id": "policies", "label": "Policies", "tier": "team", "view_kind": "compliance"},
    {"id": "conversation", "label": "Ask Venruk", "tier": "pro", "view_kind": "engineering"},
)


@dataclass(frozen=True)
class NavigationModel:
    modes: tuple[dict[str, Any], ...]
    default_mode: str
    adaptive_composition: bool
    deep_link_base: str = "/workspace"

    def to_dict(self) -> dict[str, Any]:
        return {
            "modes": list(self.modes),
            "default_mode": self.default_mode,
            "adaptive_composition": self.adaptive_composition,
            "deep_link_base": self.deep_link_base,
            "schema": "workspace_navigation/1.0",
        }


def build_navigation_model(tenant: TenantConfig) -> NavigationModel:
    rank = _TIER_ORDER.get(tenant.tier.value, 0)
    visible = [
        {**m, "face_mode": m["id"] in FACE_MODE_IDS}
        for m in _2031_MODES
        if _TIER_ORDER.get(m["tier"], 0) <= rank
    ]
    return NavigationModel(
        modes=tuple(visible),
        default_mode="engineering",
        adaptive_composition=TierFeatureGate().is_adaptive_composition(tenant),
    )


def build_deep_link(
    *,
    mode: str = "engineering",
    finding_id: str | None = None,
    widget_id: str | None = None,
    query: str | None = None,
) -> str:
    params: dict[str, str] = {"mode": mode}
    if finding_id:
        params["finding_id"] = finding_id
    if widget_id:
        params["widget"] = widget_id
    if query:
        params["q"] = query
    return f"/workspace?{urlencode(params)}"


def resolve_view_kind(mode_id: str) -> str:
    if mode_id in MODE_TO_VIEW_KIND:
        return MODE_TO_VIEW_KIND[mode_id].value
    return "engineering"
