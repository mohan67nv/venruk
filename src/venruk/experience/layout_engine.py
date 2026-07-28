"""ENG-0306 — Layout Engine — tier × persona × mode layout specs (Sprint 4)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from venruk.platform.intent import UserIntentKind
from venruk.platform.tier_gate import Tier
from venruk.projections.models import WidgetDTO

ZoneId = Literal["hero", "primary", "secondary"]


@dataclass(frozen=True)
class LayoutZone:
    zone_id: ZoneId
    widget_ids: tuple[str, ...]
    columns: int = 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "zone_id": self.zone_id,
            "widget_ids": list(self.widget_ids),
            "columns": self.columns,
        }


@dataclass(frozen=True)
class LayoutSpec:
    mode_id: str
    density: str
    columns: int
    zones: tuple[LayoutZone, ...]
    hero_widgets: tuple[str, ...]
    schema: str = "layout_spec/1.0"

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode_id": self.mode_id,
            "density": self.density,
            "columns": self.columns,
            "zones": [z.to_dict() for z in self.zones],
            "hero_widgets": list(self.hero_widgets),
            "schema": self.schema,
        }


_HERO_BY_INTENT: dict[UserIntentKind, tuple[str, ...]] = {
    "triage": ("decision-queue", "security-brief", "risk-delta"),
    "remediate": ("decision-queue", "security-reachability"),
    "investigate": ("hotspot", "security-reachability"),
    "plan": ("decision-queue", "engineering-progress"),
    "monitor": ("indicator-strip", "risk-delta"),
    "report": ("portfolio", "cto_score"),
    "review": ("engineering-brief", "health-dimensions"),
    "unknown": ("engineering-brief",),
}

_COLUMNS_BY_TIER: dict[str, int] = {
    Tier.COMMUNITY.value: 1,
    Tier.FREE.value: 1,
    Tier.PRO.value: 1,
    Tier.TEAM.value: 2,
    Tier.BUSINESS.value: 2,
    Tier.ENTERPRISE.value: 3,
}


class LayoutEngine:
    """MVP layout — tier × intent matrix; consumed by ExperienceCoordinator and projections."""

    def build_spec(
        self,
        *,
        mode_id: str,
        density: str,
        tier: Tier,
        intent_kind: UserIntentKind,
        widget_ids: list[str],
    ) -> LayoutSpec:
        hero_candidates = _HERO_BY_INTENT.get(intent_kind, ())
        hero = tuple(w for w in hero_candidates if w in widget_ids)[:2]
        remaining = [w for w in widget_ids if w not in hero]
        columns = _COLUMNS_BY_TIER.get(tier.value, 1)
        split = max(1, len(remaining) // 2) if columns > 1 else len(remaining)
        zones: list[LayoutZone] = []
        if hero:
            zones.append(LayoutZone(zone_id="hero", widget_ids=hero, columns=min(columns, 2)))
        if remaining[:split]:
            zones.append(LayoutZone(zone_id="primary", widget_ids=tuple(remaining[:split]), columns=columns))
        if remaining[split:]:
            zones.append(LayoutZone(zone_id="secondary", widget_ids=tuple(remaining[split:]), columns=columns))
        return LayoutSpec(
            mode_id=mode_id,
            density=density,
            columns=columns,
            zones=tuple(zones),
            hero_widgets=hero,
        )

    def apply(self, widgets: list[WidgetDTO], spec: LayoutSpec) -> list[WidgetDTO]:
        """Reorder widgets per layout zones and stamp zone metadata into widget data."""
        order: list[str] = []
        zone_map: dict[str, str] = {}
        for zone in spec.zones:
            for wid in zone.widget_ids:
                order.append(wid)
                zone_map[wid] = zone.zone_id
        by_id = {w.id: w for w in widgets}
        applied: list[WidgetDTO] = []
        for wid in order:
            w = by_id.get(wid)
            if w is None:
                continue
            data = dict(w.data)
            data["layout_zone"] = zone_map.get(wid, "primary")
            applied.append(
                WidgetDTO(
                    type=w.type,
                    id=w.id,
                    data=data,
                    trust_badge=w.trust_badge,
                    evidence_badge=w.evidence_badge,
                    pinned=w.pinned,
                )
            )
        seen = {w.id for w in applied}
        for w in widgets:
            if w.id not in seen:
                data = dict(w.data)
                data["layout_zone"] = "secondary"
                applied.append(WidgetDTO(type=w.type, id=w.id, data=data, trust_badge=w.trust_badge,
                                       evidence_badge=w.evidence_badge, pinned=w.pinned))
        return applied
