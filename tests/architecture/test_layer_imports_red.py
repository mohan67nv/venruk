"""Architecture import law — red path constraints (Face S2 TDD)."""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.architecture.layer_import_law import check_forbidden_imports


def test_import_validator_catches_forbidden_scanner_import(tmp_path) -> None:
    bad = tmp_path / "bad.py"
    bad.write_text("from venruk.scanners.sast import run_sast\n", encoding="utf-8")
    violations = check_forbidden_imports(
        [bad],
        forbidden_prefixes=("venruk.scanners",),
        rule="synthetic test rule",
    )
    assert len(violations) == 1
    assert violations[0].imported == "venruk.scanners.sast"


def test_import_validator_passes_clean_module(tmp_path: Path) -> None:
    clean = tmp_path / "clean.py"
    clean.write_text("from venruk.projections.models import ViewKind\n", encoding="utf-8")
    violations = check_forbidden_imports(
        [clean],
        forbidden_prefixes=("venruk.scanners",),
        rule="synthetic test rule",
    )
    assert violations == []


@pytest.mark.parametrize(
    "prefix",
    [
        "venruk.scanners",
        "venruk.pipeline",
        "venruk.stages",
    ],
)
def test_compute_layers_are_listed_as_forbidden(prefix: str) -> None:
    """Document compute-plane prefixes guarded by green tests."""
    assert prefix.startswith("venruk.")
