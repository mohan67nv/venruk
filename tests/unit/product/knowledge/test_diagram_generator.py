"""Unit tests — G-25 DiagramGenerator (P-05 Wave 2)."""
from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from venruk.product.knowledge.diagram_generator import (
    DIAGRAM_SPEC_SCHEMA,
    DiagramGenerator,
    PHASE1_DIAGRAM_KINDS,
    dependency_graph_dto,
)


@pytest.fixture
def cycle_project(tmp_path: Path) -> Path:
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "a.py").write_text("import pkg.b\n")
    (pkg / "b.py").write_text("import pkg.c\n")
    (pkg / "c.py").write_text("import pkg.a\n")
    (pkg / "d.py").write_text("import pkg.a\n")
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "pkg"\nversion = "0.1.0"\n')
    return tmp_path


def test_phase1_kinds() -> None:
    assert PHASE1_DIAGRAM_KINDS == ("architecture", "dependency", "security")


def test_dependency_spec_has_real_edges(cycle_project: Path) -> None:
    gen = DiagramGenerator()
    graph = gen.build_import_graph(cycle_project)
    assert len(graph.nodes) >= 3
    cycles = graph.find_cycles()
    assert len(cycles) >= 1

    spec = gen.generate("dependency", project_root=cycle_project, snapshot_id="snap-test")
    assert spec.schema == DIAGRAM_SPEC_SCHEMA
    assert spec.kind == "dependency"
    assert len(spec.nodes) >= 3
    assert len(spec.edges) >= 2
    assert "graph LR" in spec.mermaid
    assert spec.metadata.get("cycle_count", 0) >= 1


def test_architecture_spec_includes_instability(cycle_project: Path) -> None:
    spec = DiagramGenerator().generate("architecture", project_root=cycle_project, snapshot_id="s1")
    assert spec.kind == "architecture"
    assert all("instability" in node for node in spec.nodes)


def test_generate_lenses_returns_three_specs(cycle_project: Path) -> None:
    lenses = DiagramGenerator().generate_lenses(project_root=cycle_project, snapshot_id="s1")
    assert set(lenses.keys()) == set(PHASE1_DIAGRAM_KINDS)


def test_dependency_graph_dto_includes_lens_payload(cycle_project: Path) -> None:
    from venruk.projections.engineering_projection import build_engineering_projection
    from venruk.intelligence.services import derive_intelligence
    from venruk.workspace.builder import WorkspaceBuilder

    ws = WorkspaceBuilder().from_pipeline(cycle_project, persist=False)
    intel = derive_intelligence(ws, project_root=cycle_project)
    projection = build_engineering_projection(ws, intel)

    dto = dependency_graph_dto(projection, project_root=cycle_project)
    assert dto["dto_type"] == "DependencyGraphDTO"
    assert len(dto["lenses"]) == 3
    assert dto["edge_count"] >= 2
    assert dto["schema"] == DIAGRAM_SPEC_SCHEMA
    assert any(lens["id"] == "dependency" for lens in dto["lenses"])


def test_cli_mermaid_export_shape(cycle_project: Path) -> None:
    spec = DiagramGenerator().generate("dependency", project_root=cycle_project)
    assert spec.mermaid.startswith("graph")
    assert "-->" in spec.mermaid
