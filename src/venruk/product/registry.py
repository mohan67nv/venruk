"""ProductCapabilityRegistry — non-VPAS registry for PC-01…PC-05 + DDE (Sprint 9).

Deliberately separate from ``venruk.platform.eng_capability_registry`` (ENG-0008).
Product capabilities are user-facing packagings that CONSUME ENG-* services; they
never register as platform capabilities.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from venruk.product.feature_flags import is_product_enabled

PRODUCT_REGISTRY_VERSION = "product-capability-registry/1.0"


@dataclass(frozen=True)
class ProductCapabilityRecord:
    product_id: str          # PC-01 … PC-05, DDE
    name: str
    package: str             # e.g. "venruk.product.identity"
    feature_flag: str        # e.g. "product.identity"
    spec_doc: str
    consumes_eng: tuple[str, ...] = ()
    status: str = "partial"  # partial | implemented | missing

    def to_dict(self) -> dict[str, Any]:
        return {
            "product_id": self.product_id,
            "name": self.name,
            "package": self.package,
            "feature_flag": self.feature_flag,
            "spec_doc": self.spec_doc,
            "consumes_eng": list(self.consumes_eng),
            "status": self.status,
            "enabled": is_product_enabled(self.feature_flag),
        }


# Canonical product catalog (mirrors 00_PRODUCT_CAPABILITY_CATALOG.md + 06 plan).
_CATALOG: tuple[ProductCapabilityRecord, ...] = (
    ProductCapabilityRecord(
        "PC-01", "Engineering Identity", "venruk.product.identity", "product.identity",
        "04_DEVELOPER_DELIGHT_ENGINE.md",
        ("ENG-0004", "ENG-0101", "ENG-0109", "ENG-0114", "ENG-0209", "ENG-0304", "ENG-0406"),
    ),
    ProductCapabilityRecord(
        "PC-02", "Engineering Voice Engine", "venruk.product.voice", "product.voice",
        "04_DEVELOPER_DELIGHT_ENGINE.md",
        ("ENG-0107", "ENG-0110", "ENG-0111", "ENG-0206", "ENG-0209", "ENG-0210", "ENG-0302", "ENG-0304", "ENG-0406", "ENG-0414"),
    ),
    ProductCapabilityRecord(
        "PC-03", "AI Fix Agent", "venruk.product.fix_agent", "product.fix_agent",
        "03_AI_FIX_AGENT.md",
        ("ENG-0206", "ENG-0211", "ENG-0705", "ENG-0706", "ENG-0712", "ENG-0111", "ENG-0412"),
        status="partial",
    ),
    ProductCapabilityRecord(
        "PC-04", "Engineering Copilot", "venruk.product.copilot", "product.copilot",
        "04_ENGINEERING_COPILOT.md",
        ("ENG-0100", "ENG-0110", "ENG-0111", "ENG-0201", "ENG-0210", "ENG-0301", "ENG-0310", "ENG-0408"),
        status="partial",
    ),
    ProductCapabilityRecord(
        "PC-05", "Enterprise Features", "venruk.product.enterprise", "product.enterprise",
        "05_ENTERPRISE_FEATURES.md",
        ("ENG-0700", "ENG-0712", "ENG-0800", "ENG-0808", "ENG-0812"),
        status="partial",
    ),
    ProductCapabilityRecord(
        "DDE", "Developer Delight Engine", "venruk.product.delight", "product.delight",
        "04_DEVELOPER_DELIGHT_ENGINE.md",
        ("ENG-0210", "ENG-0211", "ENG-0304", "ENG-0805"),
        status="partial",
    ),
    ProductCapabilityRecord(
        "PC-06", "Engineering Execution Program", "venruk.product.execution", "product.execution",
        "12_ENGINEERING_EXECUTION_PROGRAM.md",
        (
            "ENG-0003", "ENG-0004", "ENG-0005", "ENG-0006", "ENG-0007",
            "ENG-0100", "ENG-0111", "ENG-0201", "ENG-0206", "ENG-0209",
            "ENG-0210", "ENG-0211", "ENG-0412", "ENG-0702", "ENG-0704",
            "ENG-0705", "ENG-0706", "ENG-0712", "ENG-0714", "ENG-0805", "ENG-0807",
        ),
        status="partial",
    ),
    ProductCapabilityRecord(
        "PC-07", "Engineering Knowledge Publishing", "venruk.product.knowledge", "product.knowledge",
        "13_ENGINEERING_KNOWLEDGE_PUBLISHING_PROGRAM.md",
        (
            "ENG-0003", "ENG-0004", "ENG-0005", "ENG-0006", "ENG-0007",
            "ENG-0100", "ENG-0101", "ENG-0103", "ENG-0104", "ENG-0105", "ENG-0106",
            "ENG-0201", "ENG-0206", "ENG-0209", "ENG-0210",
            "ENG-0304", "ENG-0400", "ENG-0406", "ENG-0413", "ENG-0414", "ENG-0415", "ENG-0416",
            "ENG-0702", "ENG-0703", "ENG-0704", "ENG-0714", "ENG-0806", "ENG-0807",
        ),
        status="partial",
    ),
    ProductCapabilityRecord(
        "PC-08", "Organization Learning", "venruk.product.learning", "product.learning",
        "14_ORGANIZATION_LEARNING_PROGRAM.md",
        (
            "ENG-0004", "ENG-0005", "ENG-0006", "ENG-0007",
            "ENG-0100", "ENG-0109", "ENG-0207", "ENG-0209",
            "ENG-0210", "ENG-0305", "ENG-0401", "ENG-0402",
            "ENG-0703", "ENG-0704", "ENG-0714", "ENG-0801", "ENG-0807",
        ),
        status="partial",
    ),
)


class ProductCapabilityRegistry:
    """Runtime registry for product-layer capabilities (non-VPAS)."""

    def __init__(self) -> None:
        self._records: dict[str, ProductCapabilityRecord] = {
            rec.product_id: rec for rec in _CATALOG
        }

    def get(self, product_id: str) -> ProductCapabilityRecord:
        if product_id not in self._records:
            raise KeyError(f"Unknown product capability: {product_id}")
        return self._records[product_id]

    def register(self, record: ProductCapabilityRecord) -> None:
        self._records[record.product_id] = record

    def list_ids(self) -> list[str]:
        return sorted(self._records.keys())

    def list_records(self) -> list[ProductCapabilityRecord]:
        return [self._records[pid] for pid in self.list_ids()]

    def enabled_records(self) -> list[ProductCapabilityRecord]:
        return [r for r in self.list_records() if is_product_enabled(r.feature_flag)]

    def as_dict(self) -> dict[str, Any]:
        return {
            "registry_version": PRODUCT_REGISTRY_VERSION,
            "count": len(self._records),
            "capabilities": [r.to_dict() for r in self.list_records()],
        }


_registry: ProductCapabilityRegistry | None = None


def get_product_registry() -> ProductCapabilityRegistry:
    global _registry
    if _registry is None:
        _registry = ProductCapabilityRegistry()
    return _registry


def reset_product_registry() -> None:
    global _registry
    _registry = None
