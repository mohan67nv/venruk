"""Venruk Product Layer (Sprint 9) — user-facing capabilities over frozen VPAS.

This package is a NON-VPAS product layer. It composes platform coordinators and
ENG-* services; it MUST NOT import ``venruk.scanners``, ``venruk.pipeline``, or
``venruk.stages`` (enforced by ``tests/architecture/test_layer_imports_green.py``).

Product capabilities register in ``ProductCapabilityRegistry`` — separate from the
ENG-0008 VPAS capability registry — and are each gated by a feature flag.
"""
from venruk.product.registry import (
    ProductCapabilityRecord,
    ProductCapabilityRegistry,
    get_product_registry,
    reset_product_registry,
)

__all__ = [
    "ProductCapabilityRecord",
    "ProductCapabilityRegistry",
    "get_product_registry",
    "reset_product_registry",
]
