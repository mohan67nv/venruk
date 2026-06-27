"""Unit tests — SBOM foundation (Sprint P5-2)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from venruk.sbom import (
    SBOMExporter,
    SBOMFormat,
    build_sbom_from_dependencies,
    collect_sbom_components,
)
from venruk.sbom.models import SBOMComponent


def test_collect_components_from_pyproject(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "demo"\nversion = "0.1.0"\n'
        'dependencies = ["requests>=2.28.0"]\n'
    )
    components = collect_sbom_components(tmp_path)
    names = {c.name for c in components}
    assert "requests" in names


def test_cyclonedx_export(tmp_path: Path) -> None:
    components = [
        SBOMComponent(name="requests", version="2.28.0", purl="pkg:pypi/requests@2.28.0")
    ]
    doc = build_sbom_from_dependencies(tmp_path, components)
    exporter = SBOMExporter()
    start = time.perf_counter()
    payload = exporter.export(doc, SBOMFormat.CYCLONEDX)
    elapsed_ms = (time.perf_counter() - start) * 1000
    assert elapsed_ms < 100, f"SBOM export took {elapsed_ms:.1f}ms (budget 100ms)"
    data = json.loads(payload)
    assert data["bomFormat"] == "CycloneDX"
    assert len(data["components"]) == 1
    assert doc.metadata.provenance.engine_name == "sbom"


def test_spdx_export(tmp_path: Path) -> None:
    components = [SBOMComponent(name="lodash", version="4.17.21", purl="pkg:npm/lodash@4.17.21")]
    doc = build_sbom_from_dependencies(tmp_path, components)
    payload = SBOMExporter().export(doc, SBOMFormat.SPDX)
    assert "SPDXVersion: SPDX-2.3" in payload
    assert "PackageName: lodash" in payload


def test_trust_metadata_in_document(tmp_path: Path) -> None:
    doc = build_sbom_from_dependencies(tmp_path, [])
    meta_dict = doc.metadata.to_dict()
    assert "platform_version" in meta_dict
    assert meta_dict["provenance"]["engine_name"] == "sbom"
    assert doc.document_id().startswith("sbom.")
