"""ENG-0114 — Capability Intelligence maturity evaluator."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from venruk.platform.eng_capability_catalog import EngCapabilityRecord
from venruk.platform.eng_capability_registry import EngCapabilityRegistry

MaturityBand = Literal["mature", "emerging", "nascent", "missing"]


@dataclass(frozen=True)
class CapabilityMaturityEntry:
    eng_id: str
    name: str
    layer: str
    status: str
    score: float
    band: MaturityBand
    module: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "eng_id": self.eng_id,
            "name": self.name,
            "layer": self.layer,
            "status": self.status,
            "score": self.score,
            "band": self.band,
            "module": self.module,
        }


@dataclass(frozen=True)
class CapabilityMaturityReport:
    registry_version: str
    capability_count: int
    average_score: float
    by_layer: dict[str, float]
    entries: tuple[CapabilityMaturityEntry, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "registry_version": self.registry_version,
            "capability_count": self.capability_count,
            "average_score": self.average_score,
            "by_layer": self.by_layer,
            "entries": [e.to_dict() for e in self.entries],
            "schema": "capability_maturity/1.0",
        }


_STATUS_SCORES = {
    "implemented": 1.0,
    "partial": 0.5,
    "missing": 0.0,
}


def _band_for_score(score: float) -> MaturityBand:
    if score >= 0.9:
        return "mature"
    if score >= 0.5:
        return "emerging"
    if score > 0.0:
        return "nascent"
    return "missing"


def evaluate_capability(record: EngCapabilityRecord) -> CapabilityMaturityEntry:
    score = _STATUS_SCORES.get(record.status, 0.0)
    if record.status == "partial" and record.module:
        score = 0.6
    if record.status == "missing" and not record.module:
        score = 0.0
    return CapabilityMaturityEntry(
        eng_id=record.eng_id,
        name=record.name,
        layer=record.layer,
        status=record.status,
        score=score,
        band=_band_for_score(score),
        module=record.module,
    )


def capability_maturity_report(
    registry: EngCapabilityRegistry,
    *,
    layer: str | None = None,
) -> CapabilityMaturityReport:
    """Produce ENG-0114 maturity report from ENG-0008 registry."""
    records = registry.list_by_layer(layer) if layer else [
        registry.get(eng_id) for eng_id in registry.list_ids()
    ]
    entries = tuple(evaluate_capability(rec) for rec in records)
    layer_scores: dict[str, list[float]] = {}
    for entry in entries:
        layer_scores.setdefault(entry.layer, []).append(entry.score)
    by_layer = {
        layer_name: round(sum(scores) / len(scores), 3)
        for layer_name, scores in layer_scores.items()
    }
    average = round(sum(e.score for e in entries) / max(len(entries), 1), 3)
    meta = registry.as_dict()
    return CapabilityMaturityReport(
        registry_version=str(meta.get("registry_version", "eng-capability-registry/1.0")),
        capability_count=len(entries),
        average_score=average,
        by_layer=by_layer,
        entries=entries,
    )
