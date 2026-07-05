"""Architecture import law — green path (Face S2)."""
from __future__ import annotations

from tests.architecture.layer_import_law import (
    validate_composition_layer,
    validate_dashboard_surface,
    validate_product_layer,
    validate_projection_layer,
)


def test_projection_layer_respects_import_law() -> None:
    violations = validate_projection_layer()
    assert not violations, "\n".join(f"{v.path}: {v.imported} ({v.rule})" for v in violations)


def test_composition_layer_respects_import_law() -> None:
    violations = validate_composition_layer()
    assert not violations, "\n".join(f"{v.path}: {v.imported} ({v.rule})" for v in violations)


def test_dashboard_surface_respects_import_law() -> None:
    violations = validate_dashboard_surface()
    assert not violations, "\n".join(f"{v.path}: {v.imported} ({v.rule})" for v in violations)


def test_product_layer_respects_import_law() -> None:
    violations = validate_product_layer()
    assert not violations, "\n".join(f"{v.path}: {v.imported} ({v.rule})" for v in violations)
